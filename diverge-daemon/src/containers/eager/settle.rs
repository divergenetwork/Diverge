//! An agent's dependencies settled after a start whose program
//! declared none.

use std::sync::Arc;

use diverge_sdk::daemon::lifecycle::Cause;

use super::{held, unkept};
use crate::containers::ToolKey;
use crate::daemon::{Daemon, Kind};
use crate::store::{AgentId, dependency_tools};

/// The agent's container is up and its registration asked the daemon
/// for no deploy at all: the agent depends on nothing — detached from
/// every dependency tool, as a registration that declared none would
/// detach it — and each left is told to read its attachments anew,
/// or, where the detaching left it nothing to keep it, removed and
/// retired. A store that
/// cannot be written leaves the attachments as they were.
pub async fn settle(daemon: &Arc<Daemon>, agent: AgentId) {
    let (left, removed) = {
        let Ok(mut tx) = daemon.store.begin().await else {
            return;
        };
        let Ok(attached) = dependency_tools::of_agent(&mut tx, agent).await else {
            return;
        };
        let Ok(left) = dependency_tools::attachments::detach_except(&mut tx, agent, &[]).await else {
            return;
        };
        let templates: Vec<String> = attached.into_iter().map(|tool| tool.template).collect();
        let Ok(removed) = dependency_tools::delete_unkept(&mut tx, &templates).await else {
            return;
        };
        if tx.commit().await.is_err() {
            return;
        }
        (left, removed)
    };
    if left.is_empty() {
        return;
    }
    // A tool no agent declares any more exposes nothing.
    crate::exposures::sync_soon(daemon);
    let left: Vec<_> = left.into_iter().filter(|id| !removed.iter().any(|gone| gone.id == *id)).collect();
    unkept(daemon, removed).await;
    for id in left {
        held(daemon, ToolKey::Dependency(id), Cause::Attachment).await;
    }
    daemon.live.changed(Kind::DependencyTools);
}
