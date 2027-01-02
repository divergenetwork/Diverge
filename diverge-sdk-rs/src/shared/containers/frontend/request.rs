//! What opens a frontend request: its method, its path and its headers.

use serde::{Deserialize, Serialize};

use crate::wire::decode::Decode;
use crate::wire::encode::{Encode, Writer};

/// The prefix every reachable path begins with.
pub const PREFIX: &str = "/frontend";

/// One HTTP request's head, as JSON: the method, the path with its
/// query, and the headers in their order.
#[derive(Debug, Clone, PartialEq, Eq, Serialize, Deserialize, Default)]
#[derive(schemars::JsonSchema)]
pub struct Head {
    /// The method, as HTTP writes it: `GET`, `POST`, ….
    pub method: String,
    /// The path and the query, as the request line carries them:
    /// `/frontend/items?page=2`. See [`reachable`](Self::reachable).
    pub path: String,
    /// The headers, each a name and a value, in their order; a name may
    /// repeat.
    #[serde(default)]
    pub headers: Vec<(String, String)>,
}

/// A frontend request as a run scope's channel carries it: the head,
/// and the write id the provider asks for the body by, as a write's
/// content is asked for.
#[derive(Debug, Clone, PartialEq, Eq, Serialize, Deserialize, Default)]
pub struct Request {
    /// The id the body is asked for by.
    pub write_id: u32,
    /// The request's head.
    #[serde(flatten)]
    pub head: Head,
}

impl Head {
    /// Whether the path is one a frontend request may reach: one
    /// [`beneath`](Self::beneath) [`PREFIX`].
    pub fn reachable(&self) -> bool {
        self.beneath(PREFIX)
    }

    /// Whether the path is one beneath `prefix`, which is what a
    /// request through one of a program's doors may reach: `/frontend`
    /// for a frontend request, `/api` for an
    /// [API request](crate::shared::containers::api).
    ///
    /// The rules:
    ///
    /// 1. It is `prefix` itself, or begins with `prefix` followed
    ///    by `/` or `?`.
    /// 2. Before the query it climbs nowhere, however it is spelled: no
    ///    segment of it is `.` or `..`, where `%2e` is read as `.`, and
    ///    `%2f` and `%5c` as the end of a segment, in either case. What
    ///    takes the path further may read them so, and a path that
    ///    climbed would reach what is not beneath `prefix`.
    /// 3. Before the query it holds no `\`, and nowhere a `#` or a
    ///    control character: no request line carries any of them, and
    ///    what takes the path further would change it, drop it, or end
    ///    the path at it.
    /// 4. Anything else is the program's to read, and reaches it as it is
    ///    written: a `%2f`, `%5c` or `%2e` that climbs nowhere among the
    ///    rest, and the whole of the query.
    pub fn beneath(&self, prefix: &str) -> bool {
        let path = self.path.as_str();
        // Rule 1.
        let Some(after) = path.strip_prefix(prefix) else {
            return false;
        };
        if !(after.is_empty() || after.starts_with('/') || after.starts_with('?')) {
            return false;
        }
        // Rule 3.
        let before = path.split('?').next().unwrap_or(path);
        if before.contains('\\') || path.contains(|character: char| character == '#' || character.is_ascii_control()) {
            return false;
        }
        // Rule 2.
        let read = before.to_ascii_lowercase().replace("%2e", ".").replace("%2f", "/").replace("%5c", "/");
        !read.split('/').any(|segment| segment == "." || segment == "..")
    }
}

impl Encode for Head {
    /// The ordinary JSON failure.
    type Error = serde_json::Error;

    fn encode(&self, out: &mut Writer<'_>) -> Result<(), Self::Error> {
        serde_json::to_writer(out, self)
    }
}

impl Decode<'_> for Head {
    /// The ordinary JSON failure.
    type Error = serde_json::Error;

    fn decode(bytes: &[u8]) -> Result<Self, Self::Error> {
        crate::wire::decode::json(bytes)
    }
}
