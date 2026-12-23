//! Deleting an agent an account holds.

use std::sync::Arc;

use diverge_sdk::civilization::endpoints::accounts::agents::delete::client::request;
use diverge_sdk::civilization::endpoints::accounts::agents::delete::server::response::Frame;
use diverge_sdk::civilization::grant::accounts::Over;
use diverge_sdk::wire::server::scope_handle::ScopeHandle;

use super::Holder;
use crate::containers;
use crate::civilization::{Civilization, Kind};
use crate::judge::{Standing, Who};
use crate::serve::reply;
use crate::store::{self, accounts_agents};

/// Serve the request and finish the scope: one answer.
pub async fn handle(scope: ScopeHandle, frame: request::Frame, who: Who, civilization: &Arc<Civilization>) {
    let answer = match serve(frame, who, civilization).await {
        Ok(answer) => answer,
        Err(error) => Frame::Error(reply::failure(&error)),
    };
    reply::reply(&scope, &answer).await;
    scope.send_response_finish().await;
}

/// The record deleted, with every tool attached to it, under the
/// lock of every one of those tools' templates; then every connect
/// for the agent on them ended and the tools looked at. Refused —
/// `Held` — while a connect for the agent holds one of them.
async fn serve(frame: request::Frame, who: Who, civilization: &Arc<Civilization>) -> Result<Frame, store::Error> {
    let mut tx = civilization.store.begin().await?;
    let Some(standing) = Standing::of(&mut tx, who).await? else {
        return Ok(Frame::Forbidden);
    };
    let holder = match super::holder(&mut tx, civilization, &standing, frame.account.as_ref(), Over::AgentsDelete).await? {
        Holder::Found(holder) => holder,
        Holder::NotFound => return Ok(Frame::NotFound),
        Holder::Forbidden => return Ok(Frame::Forbidden),
    };
    let Some(held) = accounts_agents::find(&mut tx, &holder, &frame.agent, false).await? else {
        return Ok(Frame::NotFound);
    };
    let templates: Vec<String> = held.tools.iter().map(|(_, template)| template.clone()).collect();
    store::tools::lock_all(&mut tx, &templates).await?;
    let Some(held) = accounts_agents::find(&mut tx, &holder, &frame.agent, true).await? else {
        return Ok(Frame::NotFound);
    };
    let tools: Vec<_> = held.tools.iter().map(|(tool, _)| *tool).collect();
    if super::holding(civilization, &holder, &held.agent, &tools).await {
        return Ok(Frame::Held);
    }
    accounts_agents::delete(&mut tx, held.id).await?;
    tx.commit().await?;
    super::end(civilization, &holder, &held.agent, &tools).await;
    containers::reap_now(civilization, &templates).await;
    civilization.live.changed(Kind::AccountsAgents);
    civilization.live.changed(Kind::Tools);
    Ok(Frame::Deleted)
}
