//! Attaching a tool to an agent an account holds.

use std::sync::Arc;

use diverge_sdk::civilization::endpoints::accounts::agents::attach::client::request;
use diverge_sdk::civilization::endpoints::accounts::agents::attach::server::response::Frame;
use diverge_sdk::civilization::grant::accounts::Over;
use diverge_sdk::civilization::grant::tools::Over as ToolsOver;
use diverge_sdk::shared::containers::info::Scope;
use diverge_sdk::wire::server::scope_handle::ScopeHandle;

use super::Holder;
use crate::containers::{deploy, images};
use crate::civilization::{Civilization, Kind};
use crate::judge::{Standing, Who};
use crate::serve::reply;
use crate::serve::tools::reaches;
use crate::store::{self, accounts_agents, tools, tools_templates};

/// Serve the request and finish the scope: one answer.
pub async fn handle(scope: ScopeHandle, frame: request::Frame, who: Who, civilization: &Arc<Civilization>) {
    let answer = match serve(frame, who, civilization).await {
        Ok(answer) => answer,
        Err(error) => Frame::Error(reply::failure(&error)),
    };
    reply::reply(&scope, &answer).await;
    scope.send_response_finish().await;
}

/// The tool attached to the record. The rules:
///
/// 1. **The holder's grant.** The accounts grant's `agents_attach` over
///    the account that holds the agent.
/// 2. **A tool nobody's in particular.** The template named is on
///    record, and its image's `scope` is `template`: anything else is
///    `NoTool`. One agent's own tool is served to no connect.
/// 3. **One the grants allow connecting to.** The tools grant's
///    `connect` over the tool, as the connect itself will be judged:
///    else `Forbidden`.
/// 4. **Under the template's lock**, the tool found or made there, as
///    an agent's listing finds or makes it, and attached: from then it
///    is had by the record. One attached already stays so.
async fn serve(frame: request::Frame, who: Who, civilization: &Arc<Civilization>) -> Result<Frame, store::Error> {
    let (standing, holder, record) = {
        let mut conn = civilization.store.acquire().await?;
        let Some(standing) = Standing::of(&mut conn, who).await? else {
            return Ok(Frame::Forbidden);
        };
        // Rule 1.
        let holder = match super::holder(&mut conn, civilization, &standing, frame.account.as_ref(), Over::AgentsAttach).await? {
            Holder::Found(holder) => holder,
            Holder::NotFound => return Ok(Frame::NotFound),
            Holder::Forbidden => return Ok(Frame::Forbidden),
        };
        if accounts_agents::find(&mut conn, &holder, &frame.agent, false).await?.is_none() {
            return Ok(Frame::NotFound);
        }
        // Rule 2.
        let Some(record) = tools_templates::by_id(&mut conn, &frame.tool, false).await? else {
            return Ok(Frame::NoTool);
        };
        (standing, holder, record)
    };
    let document = match images::document(civilization, &record.template.image).await? {
        Ok(document) => document,
        Err(why) => return Ok(Frame::Error(reply::failure(&why))),
    };
    let document = match deploy::holds(&record.template, document) {
        Ok(document) => document,
        Err(why) => return Ok(Frame::Error(reply::failure(&why))),
    };
    if document.scope != Scope::Template {
        return Ok(Frame::NoTool);
    }
    // Rule 4.
    let mut tx = civilization.store.begin().await?;
    tools::lock(&mut tx, &frame.tool).await?;
    if tools_templates::by_id(&mut tx, &frame.tool, false).await?.is_none() {
        return Ok(Frame::NoTool);
    }
    let Some(held) = accounts_agents::find(&mut tx, &holder, &frame.agent, true).await? else {
        return Ok(Frame::NotFound);
    };
    let tool = tools::find_or_create_template(&mut tx, &frame.tool, &standing.creator).await?;
    // Rule 3.
    if !reaches(&mut tx, civilization, &standing, ToolsOver::Connect, &tool).await? {
        return Ok(Frame::Forbidden);
    }
    accounts_agents::attach(&mut tx, held.id, tool.id).await?;
    if let Some(why) = crate::exposures::conflicts(&mut tx, &[tool.id]).await? {
        return Ok(Frame::Error(reply::failure(&why)));
    }
    tx.commit().await?;
    civilization.live.changed(Kind::AccountsAgents);
    civilization.live.changed(Kind::Tools);
    Ok(Frame::Attached)
}
