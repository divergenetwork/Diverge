//! One tool an agent's record lists.

use serde::{Deserialize, Serialize};

use crate::civilization::reference::Remote;

/// One entry of an agent's `tools`: where the tool made from the
/// template the entry is keyed by runs. The empty object `{}` for a
/// tool of this civilization; or where on another civilization it is,
/// `{"civilization":…}`, `{"civilization":…,"route":[…]}`
/// — a [`Remote`]. Untagged JSON, told
/// apart by its members: an object with any member that is no
/// [`Remote`]'s, or with a `route` and no `civilization`, does
/// not decode.
///
/// Whose a tool of this civilization is, is not said here: its template's
/// image says — the agent's own where its `scope` is `instance`, and
/// the one every agent shares where it is `template`.
#[derive(Debug, Clone, PartialEq, Eq, Hash, Serialize, Deserialize)]
#[derive(schemars::JsonSchema)]
#[serde(untagged)]
pub enum Listing {
    /// Another civilization's tool: see [`Remote`].
    Remote(Remote),
    /// A tool of this civilization: `{}`.
    Here(Here),
}

/// A tool of this civilization, as a [`Listing`] says it: the empty object.
#[derive(Debug, Clone, Copy, PartialEq, Eq, Hash, Default, Serialize, Deserialize)]
#[derive(schemars::JsonSchema)]
#[serde(deny_unknown_fields)]
pub struct Here {}

impl Default for Listing {
    /// A tool of this civilization.
    fn default() -> Self {
        Listing::Here(Here {})
    }
}

impl Listing {
    /// Where on another civilization the tool is; `None` for a tool of this
    /// civilization.
    pub fn remote(&self) -> Option<&Remote> {
        match self {
            Listing::Remote(remote) => Some(remote),
            Listing::Here(_) => None,
        }
    }
}
