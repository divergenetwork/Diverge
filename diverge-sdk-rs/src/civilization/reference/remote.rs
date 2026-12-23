//! Where another civilization's tool is.

use serde::{Deserialize, Serialize};

use crate::civilization::endpoints::civilizations::CivilizationId;

/// Where a tool another civilization runs is: the civilization, and the way
/// beyond it. One JSON object:
/// `{"civilization":…}`, `{"civilization":…,"route":[…]}`. With the tool's template, by id, it
/// names the tool: a template's id is the hash of what the template
/// says, so it is the same on every civilization.
///
/// The rules:
///
/// 1. **The civilization is a record of this civilization's**, by ID: the first
///    civilization the connect is put to.
/// 2. **The route is beyond it.** Each ID is a record of the civilization
///    before it, and the connect is relayed along them, in order, as
///    any request's [`relay`](crate::shared::relay) is. Absent when
///    empty: the tool is the first civilization's own.
/// 3. **The tool is nobody's in particular there**: one whose image's
///    `scope` is `template`. A tool that is one agent's own runs on
///    that agent's civilization and is reached from no other, so nothing
///    here names whose it is.
#[derive(Debug, Clone, PartialEq, Eq, Hash, Serialize, Deserialize)]
#[derive(schemars::JsonSchema)]
#[serde(deny_unknown_fields)]
pub struct Remote {
    /// The civilization, by the ID of this civilization's record of it.
    pub civilization: CivilizationId,
    /// The civilizations beyond it, in the order the connect is relayed
    /// along them. Absent when empty.
    #[serde(default, skip_serializing_if = "Vec::is_empty")]
    pub route: Vec<CivilizationId>,
}
