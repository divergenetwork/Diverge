//! Where exposures are served.

use serde::{Deserialize, Serialize};

/// The provider exposes: it listens for plain HTTP on `port`, and
/// forwards every request to what a connected identity exposed there
/// — see [`expose`](diverge_sdk::provider::endpoints::expose). The
/// rules:
///
/// 1. **Both required.** A section names both members; one that
///    leaves either out is refused when the file is read. The section
///    absent is no exposing at all: no port is listened on, the
///    `expose` capability is not held out, and `expose::url` and
///    `expose::run` are each answered `Unsupported`.
/// 2. **`url` is how the port is reached.** An absolute `http` or
///    `https` URL with a host, no user, no query and no fragment; a
///    trailing `/` is not kept. The provider serves plain HTTP on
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
#[serde(deny_unknown_fields)]
pub struct Expose {
    /// The base URL that reaches `port` from outside.
    pub url: String,
    /// The TCP port exposures are served on, on every interface, in
    /// plain HTTP.
    pub port: u16,
}
