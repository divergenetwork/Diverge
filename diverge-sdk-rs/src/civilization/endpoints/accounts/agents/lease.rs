//! When an agent's lease ends.

use chrono::{DateTime, Utc};
use serde::{Deserialize, Serialize};

/// An agent's lease, as a create or a renew answers it: when it ends.
/// `{"expires":…}`.
#[derive(Debug, Clone, PartialEq, Eq, Hash, Serialize, Deserialize)]
#[derive(schemars::JsonSchema)]
pub struct Lease {
    /// When the lease ends, unless it is renewed first. On the wire an
    /// RFC 3339 timestamp in UTC.
    pub expires: DateTime<Utc>,
}
