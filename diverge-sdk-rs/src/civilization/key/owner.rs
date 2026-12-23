//! Whose a tool is: one agent's, nobody's, or another civilization's.

use serde::{Deserialize, Serialize};

use super::Agent;
use crate::civilization::reference::Remote;

/// Whose a tool is, as the civilization answers it: the one agent it is for,
/// once and for all, where its image's `scope` is `instance`; nobody
/// in particular, where it is `template`; or another civilization, for a
/// tool that civilization runs — that civilization and the way to it, as the
/// request that listed it named them; such a tool is nobody's in
/// particular there. Externally tagged on the wire, snake case:
/// `{"agent":{"template":…,"index":…}}`, the string `"template"`, or
/// `{"civilization":{"civilization":…}}`.
#[derive(Debug, Clone, PartialEq, Eq, Hash, Serialize, Deserialize)]
#[derive(schemars::JsonSchema)]
#[serde(rename_all = "snake_case")]
pub enum Owner {
    /// The one agent, once and for all: a tool's whose template's
    /// image's `scope` is `instance`.
    Agent(Agent),
    /// Nobody in particular: a tool's whose template's image's `scope`
    /// is `template`.
    Template,
    /// Another civilization: see [`Remote`].
    Civilization(Remote),
}
