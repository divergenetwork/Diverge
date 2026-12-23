//! One agent an account holds, as the civilization holds it.

use std::collections::BTreeMap;

use chrono::{DateTime, Utc};
use serde::{Deserialize, Serialize};

use crate::civilization::creator::Creator;
use crate::shared::Identity;
use crate::shared::listing::Keyed;
use crate::shared::mcp::attestation::AccountAgent;

/// One agent an account holds: the account, the agent's four members,
/// the tools attached to it and whether each is connected, when its
/// lease ends, its tags, when it was created and by whom. A list sends
/// them oldest created first, and sends one again, changed, when a
/// tool attached to it comes to be connected or stops being so.
#[derive(Debug, Clone, PartialEq, Eq, Hash, Serialize, Deserialize)]
#[derive(schemars::JsonSchema)]
pub struct Agent {
    /// The account that holds the agent, by identity.
    pub identity: Identity,
    /// The agent: the civilization it is of, its template and its index
    /// there. Flattened, so its four members are this object's own.
    #[serde(flatten)]
    pub agent: AccountAgent,
    /// The tools attached to it, keyed by tool template id, sorted
    /// bytewise: the tools a connect for it may name, each with whether
    /// it is connected — see [`Attached`]. Absent when empty.
    #[serde(default, skip_serializing_if = "BTreeMap::is_empty")]
    pub tools: BTreeMap<String, Attached>,
    /// When its lease ends, unless it is renewed first: seven days
    /// after it was created or last renewed. On the wire an RFC 3339
    /// timestamp in UTC.
    pub expires: DateTime<Utc>,
    /// Its tags, sorted bytewise. Absent when empty.
    #[serde(default, skip_serializing_if = "Vec::is_empty")]
    pub tags: Vec<String>,
    /// When the create made it. On the wire an RFC 3339 timestamp in
    /// UTC.
    pub created: DateTime<Utc>,
    /// Who created it: the client, over an endpoint. One
    /// [`Creator`](crate::civilization::creator::Creator), the direct maker.
    pub creator: Creator,
}

/// One tool attached to an agent an account holds:
/// `{"connected":…}`.
#[derive(Debug, Clone, PartialEq, Eq, Hash, Serialize, Deserialize)]
#[derive(schemars::JsonSchema)]
pub struct Attached {
    /// Whether a [`tools connect`](crate::civilization::endpoints::tools::connect)
    /// for the agent is open on the tool now: one or more is `true`,
    /// none `false`.
    pub connected: bool,
}

/// Keyed by the account and the agent's four members, which do not
/// change while it is listed.
impl Keyed for Agent {
    type Key = (Identity, AccountAgent);

    fn key(&self) -> (Identity, AccountAgent) {
        (self.identity.clone(), self.agent.clone())
    }
}
