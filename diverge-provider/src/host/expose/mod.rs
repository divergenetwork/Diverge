//! The provider's exposing listener: plain HTTP on a port of its own,
//! every request forwarded to what an identity exposed there.
//!
//! The protocol's [`expose`](diverge_sdk::provider::endpoints::expose)
//! leaves three things to the provider, and this is where this
//! provider settles them:
//!
//! 1. **The base URL of an identity** is
//!    `<url>/<issuer fingerprint>/<subject fingerprint>`, `url` being
//!    the `expose` section's — see [`base`] and [`fingerprint`]. The
//!    URL of an exposure is that, `/`, and its path.
//! 2. **Where the requests arrive** is the `expose` section's `port`,
//!    on every interface, in plain HTTP — see [`listen`]. What stands
//!    in front of it, and whether that speaks TLS, is the operator's:
//!    `url` is the operator's word for how the port is reached.
//! 3. **What a caller is answered when nothing answers** — see
//!    [`listen`]: `404` for a URL nothing is exposed at, `502` for an
//!    exposure that gave no response.
//!
//! [`address`] reads the section's `url`, at the provider's start.
//! [`route`] reads a request's path as the three parts of that URL and
//! what follows them; `forward` carries one request to the exposure's
//! target and its response back, and drops it the moment the exposure
//! ends.
//!
//! Its own files are flattened into it, so everything is named
//! through this module and not through the file it lives in.

mod address;
mod fingerprint;
mod forward;
mod listen;
mod route;

pub use address::*;
pub use fingerprint::*;
pub use listen::*;
pub use route::*;
