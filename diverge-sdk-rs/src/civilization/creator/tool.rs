//! A tool as a creator.

use serde::{Deserialize, Serialize};

use crate::civilization::key;

/// A tool of the client's that made something, named once and for all
/// by the template it was made from and whose it is: see
/// [`key::Tool`]. Its members sit beside the creator's own
/// `type`: `{"type":"tool","template":…,"owner":…}`.
#[derive(Debug, Clone, PartialEq, Eq, Hash, Serialize, Deserialize)]
#[derive(schemars::JsonSchema)]
pub struct Tool {
    /// The tool template the tool was made from, by id.
    pub template: String,
    /// Whose the tool is: see [`key::Owner`].
    pub owner: key::Owner,
}
