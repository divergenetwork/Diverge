//! The address the public reaches the civilization at.

use std::fmt;
use std::str::FromStr;

use serde::{Deserialize, Serialize};

/// The address the public reaches the civilization at: what every URL of
/// what its tools expose begins with. The rules:
///
/// 1. **A scheme, a host, and a port where it is not the scheme's own.**
///    The scheme is `http` or `https`. It is kept as
///    `https://example.com`, with nothing after the host and the port.
/// 2. **No path.** A tool's path is what follows the civilization's `/`, so
///    what stands in front of the civilization hands it every path as it is.
///    Nor a user, a password, a query or a fragment.
/// 3. **It is a word, and nothing is done with it** but write it: what
///    listens there, and whether that speaks TLS, is the operator's.
#[derive(Debug, Clone, PartialEq, Eq, Serialize, Deserialize)]
#[serde(try_from = "String", into = "String")]
pub struct Url(String);

impl Url {
    /// The address of a civilization that was given none, by the port it
    /// listens on: this host's own.
    pub fn local(port: u16) -> Url {
        Url(format!("http://localhost:{port}"))
    }
}

impl fmt::Display for Url {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        f.write_str(&self.0)
    }
}

impl FromStr for Url {
    type Err = UrlError;

    fn from_str(text: &str) -> Result<Url, UrlError> {
        let parsed = url::Url::parse(text).map_err(|_| UrlError)?;
        // Rule 1.
        let served = matches!(parsed.scheme(), "http" | "https") && parsed.host_str().is_some();
        // Rule 2.
        let bare = parsed.path() == "/" && parsed.username().is_empty() && parsed.password().is_none() && parsed.query().is_none() && parsed.fragment().is_none();
        if !served || !bare {
            return Err(UrlError);
        }
        Ok(Url(parsed.origin().ascii_serialization()))
    }
}

impl TryFrom<String> for Url {
    type Error = UrlError;

    fn try_from(text: String) -> Result<Url, UrlError> {
        text.parse()
    }
}

impl From<Url> for String {
    fn from(url: Url) -> String {
        url.0
    }
}

/// A text that is no [`Url`].
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub struct UrlError;

impl fmt::Display for UrlError {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        f.write_str("it is not an http or https URL of a host and an optional port, with no path, user, query or fragment")
    }
}

impl std::error::Error for UrlError {}
