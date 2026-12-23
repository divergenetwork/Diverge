//! An agent an account holds on the civilization that serves it.

use serde::{Deserialize, Serialize};

use crate::shared::Identity;

/// An agent of another civilization's, as an account holds it on the civilization
/// it reaches — see
/// [`accounts agents`](crate::civilization::endpoints::accounts::agents):
/// by the identity of the civilization the agent is of, and the agent's
/// template and index there. One JSON object,
/// `{"civilization_issuer":…,"civilization_subject":…,"template":…,"index":…}`.
/// The rules:
///
/// 1. **Four members, and nothing else.** Together they are the
///    agent's id among the agents one account holds. A member that is
///    not one of the four does not decode.
/// 2. **Template and index, and no name.** The two never change for
///    an agent, so they name it for as long as it is. A name may
///    change, and may be given to another.
/// 3. **The account's word.** The civilization that holds the record knows
///    nothing of the agent but these four, which the account stated
///    when it made the record: it vouches for the account, whose
///    identity the handshake established, and for none of them.
#[derive(Debug, Clone, PartialEq, Eq, Hash, PartialOrd, Ord, Serialize, Deserialize)]
#[derive(schemars::JsonSchema)]
#[serde(deny_unknown_fields)]
pub struct AccountAgent {
    /// The issuer of the identity of the civilization the agent is of.
    pub civilization_issuer: String,
    /// The subject of that identity.
    pub civilization_subject: String,
    /// The template the agent was made from on that civilization, by id.
    pub template: String,
    /// Its number among the agents that civilization made from that
    /// template.
    pub index: u64,
}

impl AccountAgent {
    /// The civilization the agent is of, as an identity.
    pub fn civilization(&self) -> Identity {
        Identity { issuer: self.civilization_issuer.clone(), subject: self.civilization_subject.clone() }
    }
}
