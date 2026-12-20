//! The agent a connect is held for.

use serde::{Deserialize, Serialize};

/// An agent of an account's, as that account names it to the daemon
/// that serves it a
/// [`tools connect`](crate::daemon::endpoints::tools::connect): by its
/// template and its index on the account's own daemon. One JSON
/// object, `{"template":…,"index":…}`. The rules:
///
/// 1. **The account's word.** The daemon that serves the connect knows
///    none of the account's agents: it keeps what the connect's
///    request stated, and vouches for none of it. What it vouches for
///    is the account, whose identity the handshake established.
/// 2. **Template and index, and no name.** The two never change for
///    an agent, so they name it for as long as it is. A name may
///    change, and may be given to another.
/// 3. **For the scope's life.** A connect states it once, as it
///    opens, and it is that scope's from then on.
#[derive(Debug, Clone, PartialEq, Eq, Hash, Serialize, Deserialize)]
#[derive(schemars::JsonSchema)]
#[serde(deny_unknown_fields)]
pub struct ConnectedAgent {
    /// The template the agent was made from, by id.
    pub template: String,
    /// Its number among the agents its daemon made from that
    /// template.
    pub index: u64,
}
