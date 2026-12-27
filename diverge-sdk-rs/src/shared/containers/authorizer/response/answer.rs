//! The program's answer.

use serde::{Deserialize, Serialize};

/// What the program says: `{"authorized":true}` or
/// `{"authorized":false}`. The body of its `2xx`.
#[derive(Debug, Clone, Copy, PartialEq, Eq, Serialize, Deserialize)]
#[derive(schemars::JsonSchema)]
#[schemars(rename = "AuthorizerAnswer")]
pub struct Answer {
    /// Whether the request may be served.
    pub authorized: bool,
}
