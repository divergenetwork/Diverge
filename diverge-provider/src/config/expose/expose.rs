//! Where exposures are served.

use serde::{Deserialize, Serialize};

/// The provider exposes: it listens for plain HTTP on `port`, and
/// forwards every request to what a connected identity exposed there
/// — see [`expose`](diverge_sdk::provider::endpoints::expose). The
/// rules:
///
/// 1. **Both there, by the document or by default.** A member the
///    section leaves out is its default — the URL `http://localhost`,
///    the port `80`, which is the port that URL reaches — so
///    `expose: {}` is a provider that exposes there. The section's
///    presence is what enables exposing: the section absent is no
///    exposing at all — no port is listened on, the `expose`
///    capability is not held out, and `expose::url` and `expose::run`
///    are each answered `Unsupported` — and the defaults are the
///    section's, holding nowhere without it.
/// 2. **`url` is how the port is reached.** An absolute `http` or
///    `https` URL with a host, no user, no query and no fragment,
///    which does not end with `/`: one that does is refused, not
///    read without it. The provider serves plain HTTP on
///    `port` and nothing else: what stands in front of the port, and
///    whether that speaks TLS, is the operator's, and `url` is the
///    address that arrives here. It is checked at the provider's
///    start.
/// 3. **`port` is its own.** It is not the provider's `port`, which is
///    checked at the provider's start.
/// 4. **Every connected identity may expose.** The base URL of an
///    identity is `<url>/<issuer fingerprint>/<subject fingerprint>`,
///    a fingerprint being the first thirty-two hexadecimal characters
///    of the SHA-256 of the string, and the URL of one of its
///    exposures is that, `/`, and the exposure's path.
#[derive(Debug, Clone, PartialEq, Eq, Serialize, Deserialize)]
#[serde(deny_unknown_fields, default)]
pub struct Expose {
    /// The base URL that reaches `port` from outside. Absent,
    /// `http://localhost`.
    pub url: String,
    /// The TCP port exposures are served on, on every interface, in
    /// plain HTTP. Absent, `80`.
    pub port: u16,
}

/// The URL where the document names none: this host's own, in plain
/// HTTP, which reaches [`PORT`] and suits a provider used from the
/// host it runs on only.
const URL: &str = "http://localhost";

/// The port where the document names none: `80`, the port of HTTP,
/// which is the one [`URL`] reaches.
const PORT: u16 = 80;

/// What an `expose` section that names nothing gives: exposures
/// served on port `80` and reached at `http://localhost`.
impl Default for Expose {
    fn default() -> Self {
        Expose { url: URL.to_string(), port: PORT }
    }
}
