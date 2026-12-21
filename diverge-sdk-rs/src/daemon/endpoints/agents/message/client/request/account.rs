//! The account whose agent a message is for.

use serde::{Deserialize, Serialize};

use crate::shared::Identity;
use crate::shared::via::Via;

/// The account another daemon's agent is of, named as the caller
/// attestation names a client: its identity, and whom it asks for —
/// `{"issuer":…,"subject":…}`, with `"via":[…]` beside them where the
/// connect held for the agent came with one. A connect that came
/// through other daemons is read as the last one's, each having added
/// the client it relayed for — see [`Via`] — so two agents with the
/// same template and index behind one account are two agents where
/// their `via` differ. Absent and empty are one `via`.
#[derive(Debug, Clone, PartialEq, Eq, Hash, Serialize, Deserialize)]
#[derive(schemars::JsonSchema)]
pub struct Account {
    /// The account's identity.
    #[serde(flatten)]
    pub identity: Identity,
    /// Whom the account asks for: see [`Via`]. Absent, itself.
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub via: Option<Via>,
}

impl Account {
    /// The clients the account asks for, furthest first: none where
    /// `via` is absent.
    pub fn chain(&self) -> &[Identity] {
        self.via.as_ref().map_or(&[], |via| via.0.as_slice())
    }
}
