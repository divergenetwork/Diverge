//! That a provider exposes.

use serde::{Deserialize, Serialize};

/// The provider serves [`expose`](crate::provider::endpoints::expose):
/// an object with no member. The rules:
///
/// 1. **Present is the whole of it.** A provider that exposes states
///    the object, `{}`. A provider that does not states no object at
///    all.
/// 2. **No member.** The object has no member, and an object with one
///    does not decode. The URL an exposure is reached at is answered
///    by [`expose::url`](crate::provider::endpoints::expose::url), and
///    is not a capability.
#[derive(Debug, Clone, Copy, PartialEq, Eq, Hash, Default, Serialize, Deserialize)]
#[derive(schemars::JsonSchema)]
#[serde(deny_unknown_fields)]
pub struct ExposeCapabilities {}
