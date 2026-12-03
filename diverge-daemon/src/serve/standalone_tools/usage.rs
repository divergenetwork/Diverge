//! How much a standalone tool's container is using.

use std::sync::Arc;

use diverge_sdk::daemon::grant::standalone_tools::Over;
use diverge_sdk::daemon::reference;
use diverge_sdk::daemon::usage::Frame;
use diverge_sdk::wire::server::scope_handle::ScopeHandle;

use super::{reaches, resolve};
use crate::containers::ToolKey;
use crate::daemon::Daemon;
use crate::judge::{self, Standing, Who};
use crate::serve::reply;
use crate::serve::usage::{self, Which};
use crate::store;

/// Answer, and finish the scope.
pub async fn handle(scope: ScopeHandle, tool: reference::Tool, which: Which, who: Who, daemon: &Arc<Daemon>) {
    let answer = match serve(&scope, &tool, which, who, daemon).await {
        Ok(answer) => answer,
        Err(error) => Frame::Error(reply::failure(&error)),
    };
    reply::reply(&scope, &answer).await;
    scope.send_response_finish().await;
}

/// `Forbidden` with no `usage` grant at all; `NotFound`; `Forbidden`
/// for a tool the grants do not reach; `NotDeployed` for one whose
/// container is not up, which nothing here starts; else the
/// provider's answer (see [`usage::of_tool`]).
async fn serve(scope: &ScopeHandle, reference: &reference::Tool, which: Which, who: Who, daemon: &Arc<Daemon>) -> Result<Frame, store::Error> {
    let mut conn = daemon.store.acquire().await?;
    let Some(standing) = Standing::of(&mut conn, who).await? else {
        return Ok(Frame::Forbidden);
    };
    if !judge::standalone_tools::holds(&standing, Over::Usage) {
        return Ok(Frame::Forbidden);
    }
    let Some(tool) = resolve(&mut conn, reference, false).await? else {
        return Ok(Frame::NotFound);
    };
    let reached = reaches(&mut conn, daemon, &standing, Over::Usage, &tool).await?;
    drop(conn);
    if !reached {
        return Ok(Frame::Forbidden);
    }
    scope.allowed().await;
    let Some(run) = daemon.live.tool_run(ToolKey::Record(tool.id)).await else {
        return Ok(Frame::NotDeployed);
    };
    Ok(usage::of_tool(daemon, &run, which).await)
}
