//! What the announcer takes as its arguments: the tags its one grant
//! reaches.
//!
//! The tags are the plane's, stated here so the tool is built for one
//! world: `at:nexus-inference-alpha` and whatever else that world
//! names. A tool may not reach an agent the plane has not tagged, and
//! the daemon is what enforces it — this program never decides.

use serde::{Deserialize, Serialize};

/// The arguments an announcer is made with.
#[derive(Debug, Clone, PartialEq, Serialize, Deserialize, schemars::JsonSchema)]
#[serde(deny_unknown_fields)]
pub struct Arguments {
    /// The tags a message may reach: one or more, each a tag the plane
    /// puts on an agent — `<prefix><slug>` — and no other. An agent
    /// carrying none of them is refused by the daemon, whatever this
    /// tool asks.
    pub tags: Vec<String>,
}

impl Arguments {
    /// The arguments as a grant can take them, or why they are not.
    ///
    /// Each tag is 1 to 64 characters of lowercase letters, digits and
    /// `-`, `_`, `:`, `.`: a tag the daemon compares and never reads,
    /// so the vocabulary is the plane's and the shape is checked here
    /// rather than discovered at the first message.
    pub fn checked(&self) -> Result<&Arguments, String> {
        if self.tags.is_empty() {
            return Err("`tags` names at least one tag: a grant that reaches nothing serves nothing".to_string());
        }
        for tag in &self.tags {
            let usable = !tag.is_empty()
                && tag.len() <= 64
                && tag.chars().all(|c| c.is_ascii_lowercase() || c.is_ascii_digit() || matches!(c, '-' | '_' | ':' | '.'));
            if !usable {
                return Err(format!("{tag:?} is not a tag: 1 to 64 characters of lowercase letters, digits and `-`, `_`, `:`, `.`"));
            }
        }
        Ok(self)
    }
}
