//! What follows a tool named, or named no more.

use std::sync::Arc;

use diverge_sdk::civilization::lifecycle::Cause;

use crate::civilization::{Civilization, Kind};
use crate::containers::eager;
use crate::store::ToolId;

/// The transaction that changed what names `changed` has committed:
/// each is told to read
/// who holds it anew, which starts an eager one that came to be named
/// and leaves one named no more to its idle clock.
pub async fn settle(civilization: &Arc<Civilization>, changed: &[ToolId]) {
    if changed.is_empty() {
        return;
    }
    for tool in changed {
        eager::held(civilization, *tool, Cause::Authorizer).await;
    }
    civilization.live.changed(Kind::Tools);
}
