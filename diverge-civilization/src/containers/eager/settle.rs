//! An agent's declarations settled after a start whose program
//! declared none.

use std::sync::Arc;

use diverge_sdk::civilization::lifecycle::Cause;

use super::held;
use crate::civilization::{Civilization, Kind};
use crate::store::{AgentId, tools};

/// The agent's container is up and its registration asked the civilization
/// for no deploy at all: the agent declares nothing — every tool it
/// had as a dependency declared no more, as a registration that
/// declared none would leave it — and each it has no more is told to
/// read who has it anew. Each is kept, whether anything has it still or
/// not. What the agent's record lists is left as it is.
/// A store that cannot be written leaves the holds as they were.
pub async fn settle(civilization: &Arc<Civilization>, agent: AgentId) {
    let outcome = async {
        let mut tx = civilization.store.begin().await?;
        let left = tools::holds::undeclare_except(&mut tx, agent, &[]).await?;
        tx.commit().await?;
        Ok::<_, crate::store::Error>(left)
    }
    .await;
    let Ok(left) = outcome else {
        return;
    };
    if left.is_empty() {
        return;
    }
    // A tool the agent declares no more exposes nothing on its
    // account.
    crate::exposures::sync_soon(civilization);
    for id in left {
        held(civilization, id, Cause::Attachment).await;
    }
    civilization.live.changed(Kind::Tools);
}
