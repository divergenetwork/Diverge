//! The agent as a patch sees it.

use std::collections::BTreeMap;

use serde::{Deserialize, Serialize};

use super::Listing;

/// The members of an agent an edit may change, as one JSON document:
/// what a patch is applied to, and what its result must be again —
/// every member present, a member the patch takes away read as
/// absent or empty, and no member this type does not have.
///
/// # The agent's own, and nothing of its template
///
/// Nothing the template says is in this document, and no patch
/// reaches it: the image, the limits and the arguments are the
/// agent's for its life.
///
/// # The tools
///
/// [`tools`](Self::tools) is the one member a create does not name: an
/// agent is made with none, and given them by an edit. It is an
/// object, keyed by tool template, so that one tool is added by one
/// `add` and taken by one `remove`, each naming its own key and
/// reading nothing of the rest: `{"op":"add","path":"/tools/<id>",
/// "value":{}}`, `{"op":"remove","path":"/tools/<id>"}`. It is the one
/// member that changes while the agent's container runs, whatever the
/// agent is doing: see
/// [`edit`](crate::civilization::endpoints::agents::edit) for how each
/// change is made.
///
/// # What is not here
///
/// The template, the index, who made the agent and when: none of them
/// changes after the create. Nor is what the agent's program declares:
/// the tools it has as dependencies are its registration's to say.
#[derive(Debug, Clone, PartialEq, Default, Serialize, Deserialize)]
#[derive(schemars::JsonSchema)]
#[serde(deny_unknown_fields)]
pub struct Editable {
    /// The name, unique among the caller's agents; another's is the
    /// edit's `InUse`. `null`, the agent has no name, and is reached
    /// once and for all only.
    #[serde(default)]
    pub name: Option<String>,
    /// The tools the agent's record lists, each keyed by the id of the
    /// tool template it is made from, its value `{}`. See [`Listing`].
    #[serde(default)]
    pub tools: BTreeMap<String, Listing>,
}
