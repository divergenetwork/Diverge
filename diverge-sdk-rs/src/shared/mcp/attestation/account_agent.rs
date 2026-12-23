//! An agent an account holds on the daemon that serves it.

use serde::{Deserialize, Serialize};

use crate::shared::Identity;

/// An agent of another daemon's, as an account holds it on the daemon
/// it reaches — see
/// [`accounts agents`](crate::daemon::endpoints::accounts::agents):
/// by the identity of the daemon the agent is of, and the agent's
/// template and index there. One JSON object,
/// `{"daemon_issuer":…,"daemon_subject":…,"template":…,"index":…}`.
/// The rules:
///
/// 1. **Four members, and nothing else.** Together they are the
///    agent's id among the agents one account holds. A member that is
///    not one of the four does not decode.
/// 2. **Template and index, and no name.** The two never change for
///    an agent, so they name it for as long as it is. A name may
///    change, and may be given to another.
/// 3. **The account's word.** The daemon that holds the record knows
///    nothing of the agent but these four, which the account stated
///    when it made the record: it vouches for the account, whose
///    identity the handshake established, and for none of them.
#[derive(Debug, Clone, PartialEq, Eq, Hash, PartialOrd, Ord, Serialize, Deserialize)]
#[derive(schemars::JsonSchema)]
#[serde(deny_unknown_fields)]
pub struct AccountAgent {
    /// The issuer of the identity of the daemon the agent is of.
    pub daemon_issuer: String,
    /// The subject of that identity.
    pub daemon_subject: String,
    /// The template the agent was made from on that daemon, by id.
    pub template: String,
    /// Its number among the agents that daemon made from that
    /// template.
    pub index: u64,
}

impl AccountAgent {
    /// The daemon the agent is of, as an identity.
    pub fn daemon(&self) -> Identity {
        Identity { issuer: self.daemon_issuer.clone(), subject: self.daemon_subject.clone() }
    }
}
