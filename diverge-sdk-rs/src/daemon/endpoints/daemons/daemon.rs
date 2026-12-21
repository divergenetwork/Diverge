//! One remote daemon, as this daemon records it.

use chrono::{DateTime, Utc};
use serde::{Deserialize, Serialize};

use super::DaemonId;
use crate::daemon::creator::Creator;
use crate::shared::Identity;
use crate::shared::listing::Keyed;

/// One remote daemon this daemon reaches: a record of one account of
/// ours there. The rules:
///
/// 1. **The ID** is how a relay, and an agent's listing of a tool the
///    remote runs, name it: the hash
///    of `daemon` and `identity` — see [`DaemonId::of`] — so
///    neither ever changes. The description, the address and the
///    tags do.
/// 2. **The remote** is `daemon`, the identity the remote daemon answers
///    a handshake as. Several records may name the same remote: each is
///    another account of ours there.
/// 3. **Ours** is `identity`, the identity this daemon presents to it,
///    one of the host's, from whatever issuer: it need not be the
///    remote's.
/// 4. **Reached** by dialling `address`, over a pool of connections
///    the daemon keeps to it: see the rules of [`daemons`](super).
#[derive(Debug, Clone, PartialEq, Eq, Hash, Serialize, Deserialize)]
#[derive(schemars::JsonSchema)]
pub struct Daemon {
    /// The ID: what it reaches and as whom, hashed. Unique among the
    /// records.
    pub id: DaemonId,
    /// What it is, in the caller's words; empty where none was given.
    pub description: String,
    /// The remote daemon, by the identity it answers as.
    pub daemon: Identity,
    /// The identity this daemon presents to it: our account there.
    pub identity: Identity,
    /// Where it is dialled: `host:port`, or a URL with a scheme of its
    /// own, as the caller wrote it. Empty where none was given: the
    /// remote is not reached until one is.
    pub address: String,
    /// The tags on it, sorted.
    pub tags: Vec<String>,
    /// When it was added.
    pub created: DateTime<Utc>,
    /// Who added it.
    pub creator: Creator,
    /// How many connections this daemon has open to it now: those it
    /// keeps, whether or not anything uses them, and `0` while the
    /// remote is not reached or the record has no address.
    pub connections: u64,
}

/// Keyed by the ID.
impl Keyed for Daemon {
    type Key = DaemonId;

    fn key(&self) -> DaemonId {
        self.id
    }
}
