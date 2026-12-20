//! A tool's run.

use serde::{Deserialize, Serialize};

use crate::daemon::agent_log::Provider;

/// The tool's container, while it runs: where, and under what id. A
/// tool has at most one run — a lazy tool's while it is used, an
/// eager tool's for as long as the daemon keeps it up — and none
/// while its container is down: a tool between runs has no run until
/// it runs again.
#[derive(Debug, Clone, PartialEq, Eq, Hash, Serialize, Deserialize)]
#[derive(schemars::JsonSchema)]
pub struct Run {
    /// The provider the container runs on. See [`Provider`]. For
    /// another daemon's tool, which runs on no provider of this
    /// daemon's, the identity is that daemon's.
    pub provider: Provider,
    /// The container's id, as the provider's run answered it: empty
    /// for another daemon's tool, whose container is that daemon's.
    pub id: String,
}
