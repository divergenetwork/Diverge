//! What narrows a list of the agents accounts hold.

use chrono::{DateTime, Utc};
use serde::{Deserialize, Serialize};

use crate::shared::Identity;

/// The filter over the agents accounts hold: every member optional,
/// and every one given a condition an agent passes or does not. In a
/// [list request](super::Frame) it is flattened into the request and
/// narrows what the civilization sends. A filter with no member given passes
/// every agent.
///
/// # Any one of, every one of
///
/// A member that lists candidates matches an agent that is any one of
/// them, or has any one of them; `all_tags` an agent that carries every
/// one of them, `any_tags` one that carries any one of them. An empty
/// list is absent, and matches every agent.
#[derive(Debug, Clone, PartialEq, Eq, Hash, Default, Serialize, Deserialize)]
#[derive(schemars::JsonSchema)]
pub struct Filter {
    /// Held by any one of these accounts, by identity.
    #[serde(default, skip_serializing_if = "Vec::is_empty")]
    pub identities: Vec<Identity>,
    /// Of any one of these civilizations, by the identity of the civilization the
    /// agent is of: its `civilization_issuer` and `civilization_subject`.
    #[serde(default, skip_serializing_if = "Vec::is_empty")]
    pub civilizations: Vec<Identity>,
    /// Made from any one of these templates on its civilization, by id.
    #[serde(default, skip_serializing_if = "Vec::is_empty")]
    pub templates: Vec<String>,
    /// With any one of these tools attached, by tool template id.
    #[serde(default, skip_serializing_if = "Vec::is_empty")]
    pub tools: Vec<String>,
    /// Every one of these among the agent's tags, as
    /// [`tag`](crate::civilization::endpoints::accounts::agents::tag) put
    /// them. Absent when empty, and then any tags.
    #[serde(default, skip_serializing_if = "Vec::is_empty")]
    pub all_tags: Vec<String>,
    /// Any one of these among the agent's tags; with `all_tags`, both
    /// hold. Absent when empty, and then any tags.
    #[serde(default, skip_serializing_if = "Vec::is_empty")]
    pub any_tags: Vec<String>,
    /// The earliest `created` to list, inclusive; absent, no earliest.
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub created_from: Option<DateTime<Utc>>,
    /// The latest `created` to list, inclusive; absent, no latest.
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub created_to: Option<DateTime<Utc>>,
}
