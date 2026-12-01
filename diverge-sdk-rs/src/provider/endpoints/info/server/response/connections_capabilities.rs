//! That a provider relays daemon connections.

use serde::{Deserialize, Serialize};

/// The provider serves
/// [`daemons::accept`](crate::provider::endpoints::daemons::accept)
/// and [`daemons::connect`](crate::provider::endpoints::daemons::connect):
/// an object with no member. The rules:
///
/// 1. **Present is the whole of it.** A provider that relays a daemon
///    connection between two identities connected to it states the
///    object, `{}`. A provider that relays none states no object at
///    all.
/// 2. **No member.** The object has no member, and an object with one
///    does not decode.
/// 3. **Both, or neither.** The object governs the accept and the
///    connect together: a provider serves both or answers both
///    `Unsupported`.
/// 4. **Independent.** It says nothing of
///    [`discovery`](super::Capabilities::discovery) or of
///    [`messages`](super::Capabilities::messages): a provider states
///    any of the three without the others.
#[derive(Debug, Clone, Copy, PartialEq, Eq, Hash, Default, Serialize, Deserialize)]
#[derive(schemars::JsonSchema)]
#[serde(deny_unknown_fields)]
pub struct ConnectionsCapabilities {}
