//! Deleting an agent an account holds.

use std::sync::Arc;

use diverge_sdk::daemon::endpoints::accounts::agents::delete::client::request;
use diverge_sdk::daemon::endpoints::accounts::agents::delete::server::response::Frame;
use diverge_sdk::daemon::grant::accounts::Over;
use diverge_sdk::wire::server::scope_handle::ScopeHandle;

use super::Holder;
use crate::containers;
use crate::daemon::{Daemon, Kind};
use crate::judge::{Standing, Who};
use crate::serve::reply;
use crate::store::{self, accounts_agents};

/// Serve the request and finish the scope: one answer.
pub async fn handle(scope: ScopeHandle, frame: request::Frame, who: Who, daemon: &Arc<Daemon>) {
    let answer = match serve(frame, who, daemon).await {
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
async fn serve(frame: request::Frame, who: Who, daemon: &Arc<Daemon>) -> Result<Frame, store::Error> {
    let mut tx = daemon.store.begin().await?;
    let Some(standing) = Standing::of(&mut tx, who).await? else {
        return Ok(Frame::Forbidden);
    };
    let holder = match super::holder(&mut tx, daemon, &standing, frame.account.as_ref(), Over::AgentsDelete).await? {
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
    if super::holding(daemon, &holder, &held.agent, &tools).await {
        return Ok(Frame::Held);
    }
    accounts_agents::delete(&mut tx, held.id).await?;
    tx.commit().await?;
    super::end(daemon, &holder, &held.agent, &tools).await;
    containers::reap_now(daemon, &templates).await;
    daemon.live.changed(Kind::AccountsAgents);
    daemon.live.changed(Kind::Tools);
    Ok(Frame::Deleted)
}
