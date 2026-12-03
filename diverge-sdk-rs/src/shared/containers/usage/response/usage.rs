//! A count of bytes in use.

use serde::{Deserialize, Serialize};

/// How much a container is using, in bytes, as the provider measured
/// it when it answered. One JSON object of one member:
/// `{"bytes":435595145}`.
#[derive(Debug, Clone, Copy, PartialEq, Eq, Hash, Serialize, Deserialize)]
#[derive(schemars::JsonSchema)]
pub struct Usage {
    /// The count, in bytes.
    pub bytes: u64,
}
