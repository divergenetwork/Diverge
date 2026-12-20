//! Where another daemon's tool is.

use serde::{Deserialize, Serialize};

use crate::daemon::endpoints::daemons::DaemonId;

/// Where a tool another daemon runs is: the daemon, and the way
/// beyond it. One JSON object:
/// `{"daemon":…}`, `{"daemon":…,"route":[…]}`. With the tool's template, by id, it
/// names the tool: a template's id is the hash of what the template
/// says, so it is the same on every daemon.
///
/// The rules:
///
/// 1. **The daemon is a record of this daemon's**, by ID: the first
///    daemon the connect is put to.
/// 2. **The route is beyond it.** Each ID is a record of the daemon
///    before it, and the connect is relayed along them, in order, as
///    any request's [`relay`](crate::shared::relay) is. Absent when
///    empty: the tool is the first daemon's own.
/// 3. **The tool is nobody's in particular there**: one whose image's
///    `scope` is `template`. A tool that is one agent's own runs on
///    that agent's daemon and is reached from no other, so nothing
///    here names whose it is.
#[derive(Debug, Clone, PartialEq, Eq, Hash, Serialize, Deserialize)]
#[derive(schemars::JsonSchema)]
#[serde(deny_unknown_fields)]
pub struct Remote {
    /// The daemon, by the ID of this daemon's record of it.
    pub daemon: DaemonId,
    /// The daemons beyond it, in the order the connect is relayed
    /// along them. Absent when empty.
    #[serde(default, skip_serializing_if = "Vec::is_empty")]
    pub route: Vec<DaemonId>,
}
