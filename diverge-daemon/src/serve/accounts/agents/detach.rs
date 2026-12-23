//! Detaching a tool from an agent an account holds.

use std::sync::Arc;

use diverge_sdk::daemon::endpoints::accounts::agents::detach::client::request;
use diverge_sdk::daemon::endpoints::accounts::agents::detach::server::response::Frame;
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

/// The tool detached under its template's lock; then every connect
/// for the agent on it ended and the tool looked at. Refused — `Held`
/// — while a connect for the agent holds it. A tool not attached is
/// detached already.
async fn serve(frame: request::Frame, who: Who, daemon: &Arc<Daemon>) -> Result<Frame, store::Error> {
    let mut tx = daemon.store.begin().await?;
    let Some(standing) = Standing::of(&mut tx, who).await? else {
        return Ok(Frame::Forbidden);
    };
    let holder = match super::holder(&mut tx, daemon, &standing, frame.account.as_ref(), Over::AgentsDetach).await? {
        Holder::Found(holder) => holder,
        Holder::NotFound => return Ok(Frame::NotFound),
        Holder::Forbidden => return Ok(Frame::Forbidden),
    };
    store::tools::lock(&mut tx, &frame.tool).await?;
    let Some(held) = accounts_agents::find(&mut tx, &holder, &frame.agent, true).await? else {
        return Ok(Frame::NotFound);
    };
    let Some(tool) = held.tools.iter().find(|(_, template)| *template == frame.tool).map(|(tool, _)| *tool) else {
        return Ok(Frame::Detached);
    };
    if super::holding(daemon, &holder, &held.agent, &[tool]).await {
        return Ok(Frame::Held);
    }
    accounts_agents::detach(&mut tx, held.id, tool).await?;
    tx.commit().await?;
    super::end(daemon, &holder, &held.agent, &[tool]).await;
    containers::reap_now(daemon, std::slice::from_ref(&frame.tool)).await;
    daemon.live.changed(Kind::AccountsAgents);
    daemon.live.changed(Kind::Tools);
    Ok(Frame::Detached)
}
