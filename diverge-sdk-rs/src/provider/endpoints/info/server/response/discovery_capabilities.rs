//! That a provider lists the identities announced on it.

use serde::{Deserialize, Serialize};

/// The provider serves
/// [`daemons::announce`](crate::provider::endpoints::daemons::announce)
/// and [`daemons::list`](crate::provider::endpoints::daemons::list):
/// an object with no member. The rules:
///
/// 1. **Present is the whole of it.** A provider on which an identity
///    may be announced and found states the object, `{}`. A provider
///    on which none may states no object at all.
/// 2. **No member.** The object has no member, and an object with one
///    does not decode.
/// 3. **Both, or neither.** The object governs the announce and the
///    listing together: a provider serves both or answers both
///    `Unsupported`.
/// 4. **Independent.** It says nothing of
///    [`connections`](super::Capabilities::connections) or of
///    [`messages`](super::Capabilities::messages): a provider states
///    any of the three without the others. A caller that would reach
///    an identity it cannot find here knows that identity some other
///    way.
#[derive(Debug, Clone, Copy, PartialEq, Eq, Hash, Default, Serialize, Deserialize)]
#[derive(schemars::JsonSchema)]
#[serde(deny_unknown_fields)]
pub struct DiscoveryCapabilities {}
