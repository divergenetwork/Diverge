//! The account whose agent a message is for, and the agent as named.

use serde::{Deserialize, Serialize};

use crate::civilization::reference;
use crate::shared::Identity;
use crate::shared::mcp::attestation::AccountAgent;

/// The account another civilization's agent is held by, named as the caller
/// attestation names a client: its identity, `{"issuer":…,"subject":…}`.
#[derive(Debug, Clone, PartialEq, Eq, Hash, Serialize, Deserialize)]
#[derive(schemars::JsonSchema)]
pub struct Account {
    /// The account's identity.
    #[serde(flatten)]
    pub identity: Identity,
}

/// The agent a message is for, as the request names it: one of this
/// civilization's, by a [`reference::Agent`], or — beside an [`Account`] —
/// one that account holds here, by the four members of an
/// [`AccountAgent`]. Untagged JSON: the four-member object is read
/// first, and an object that is neither does not decode.
#[derive(Debug, Clone, PartialEq, Eq, Hash, Serialize, Deserialize)]
#[derive(schemars::JsonSchema)]
#[serde(untagged)]
pub enum Recipient {
    /// An agent an account holds here, as the caller attestation
    /// names it: `{"civilization_issuer":…,"civilization_subject":…,"template":…,"index":…}`.
    Held(AccountAgent),
    /// One of this civilization's agents: `{"name":…}` or
    /// `{"template":…,"index":…}`.
    Here(reference::Agent),
}
