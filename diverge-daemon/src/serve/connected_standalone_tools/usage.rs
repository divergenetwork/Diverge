//! How much a connected standalone tool's container is using: asked
//! of the daemon that owns the tool.

use std::sync::Arc;

use diverge_sdk::daemon::endpoints::standalone_tools::{disk_usage, memory_usage};
use diverge_sdk::daemon::grant::connected_standalone_tools::Over;
use diverge_sdk::daemon::reference;
use diverge_sdk::daemon::usage::Frame;
use diverge_sdk::shared::relay::Relay;
use diverge_sdk::wire::server::scope_handle::ScopeHandle;

use super::{reaches, resolve};
use crate::daemon::Daemon;
use crate::daemons;
use crate::judge::{self, Standing, Who};
use crate::serve::reply;
use crate::serve::usage::Which;
use crate::store;

/// Answer, and finish the scope.
pub async fn handle(scope: ScopeHandle, tool: reference::ConnectedStandaloneTool, which: Which, who: Who, daemon: &Arc<Daemon>) {
    let answer = match serve(&scope, &tool, which, who, daemon).await {
        Ok(answer) => answer,
        Err(error) => Frame::Error(reply::failure(&error)),
    };
    reply::reply(&scope, &answer).await;
    scope.send_response_finish().await;
}

/// `Forbidden` with no `usage` grant at all; `NotFound`; `Forbidden`
/// for a tool the grants do not reach; else what the owning daemon
/// answers. The rules:
///
/// 1. **Judged here first**, by this daemon's `usage` grant over
///    connected standalone tools, before anything leaves it.
/// 2. **Asked as the owner's own tool.** The request sent is the
///    owner's `standalone_tools` `memory_usage` or `disk_usage`,
///    naming the tool by its template and index there, relayed along
///    the record's route where it has one, over the connection this
///    daemon keeps to that daemon.
/// 3. **The owner's answer is the answer**, every variant of it: its
///    `NotDeployed` is its container not up, and its `Forbidden` and
///    its `NotFound` are its word on this daemon's account and on the
///    tool, said as they are.
/// 4. **A daemon not reached is the error**: its record gone, no
///    connection made, or the ask unanswered.
/// 5. **The tool's own connection is not needed.** Whether this
///    daemon has the tool joined now changes nothing, and nothing is
///    joined for the question.
async fn serve(scope: &ScopeHandle, reference: &reference::ConnectedStandaloneTool, which: Which, who: Who, daemon: &Arc<Daemon>) -> Result<Frame, store::Error> {
    let mut conn = daemon.store.acquire().await?;
    let Some(standing) = Standing::of(&mut conn, who).await? else {
        return Ok(Frame::Forbidden);
    };
    // Rule 1.
    if !judge::connected_standalone_tools::holds(&standing, Over::Usage) {
        return Ok(Frame::Forbidden);
    }
    let Some(tool) = resolve(&mut conn, reference, false).await? else {
        return Ok(Frame::NotFound);
    };
    if !reaches(&mut conn, daemon, &standing, Over::Usage, &tool).await? {
        return Ok(Frame::Forbidden);
    }
    let record = store::daemons::by_id(&mut conn, tool.daemon, false).await?;
    drop(conn);
    scope.allowed().await;
    // Rule 4.
    let Some(record) = record else {
        return Ok(Frame::Error(reply::failure(&"the daemon that owns the tool is on record no longer")));
    };
    let peer = match daemons::connect(daemon, &record).await {
        Ok(peer) => peer,
        Err(error) => return Ok(Frame::Error(reply::failure(&error))),
    };
    // Rule 2.
    let named: reference::Tool = tool.tool.clone().into();
    let relay = (!tool.route.is_empty()).then(|| Relay(tool.route.clone()));
    let handle = &peer.connected.handle;
    // Rules 3 and 4.
    Ok(match which {
        Which::Memory => {
            let request = memory_usage::client::request::Frame { tool: named, relay };
            memory_usage::client::execute::execute(handle, &request).await.unwrap_or_else(|error| Frame::Error(reply::failure(&error)))
        }
        Which::Disk => {
            let request = disk_usage::client::request::Frame { tool: named, relay };
            disk_usage::client::execute::execute(handle, &request).await.unwrap_or_else(|error| Frame::Error(reply::failure(&error)))
        }
    })
}
