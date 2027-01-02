//! One exposure, as a get and a list answer it.

use serde::{Deserialize, Serialize};

use super::Door;

/// Where one [`Expose`](super::Expose) of a tool is reached: the door,
/// the path it has, and its URL. A tool's exposures are its template's, in
/// order, for as long as something has the tool.
///
/// ```json
/// {"door":"frontend","path":"3f9c…","url":"https://…/3f9c…"}
/// ```
#[derive(Debug, Clone, PartialEq, Eq, Serialize, Deserialize)]
#[derive(schemars::JsonSchema)]
pub struct Exposure {
    /// Which door.
    pub door: Door,
    /// The last part of its URL: the entry's own, or the one the
    /// civilization derived.
    pub path: String,
    /// The whole URL: the address the public reaches the civilization at,
    /// a `/`, and the path.
    pub url: String,
}
