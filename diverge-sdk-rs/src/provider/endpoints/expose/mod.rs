//! Serving a frontend or an API to the public, through the provider.
//!
//! A provider that exposes accepts HTTP requests at URLs of its own
//! and forwards each to what a connected identity exposed there: a
//! door of a tool container the provider runs for that identity, or
//! the identity's own connection. Two requests:
//!
//! | request | does |
//! |---------|------|
//! | [`url`] | answers the base URL of the caller's identity |
//! | [`run`] | exposes one path beneath that base, for as long as its scope is open |
//!
//! The rules:
//!
//! 1. **The capability.** A provider that exposes states
//!    [`expose`](crate::provider::endpoints::info::server::response::Capabilities::expose)
//!    among its capabilities. A provider that does not answers each of
//!    the two requests with exactly one response, `Unsupported`, and
//!    the finish follows it.
//! 2. **One base per identity.** The provider answers every
//!    [`url`] of one identity with the same base URL. The base URLs of
//!    two identities differ. How a provider makes them differ is not
//!    stated here.
//! 3. **The URL of an exposure.** The URL of an exposure is the base
//!    URL of the identity that opened it, followed by `/`, followed by
//!    the exposure's [`path`]. A request to that URL, or to any URL
//!    beneath it, is a request to the exposure.
//! 4. **A path is the identity's.** Two exposures of one identity
//!    never have the same path. Two exposures of two identities may.
//! 5. **The scope is the exposure.** An exposure exists from its
//!    `Exposed` to the finish of its [`run`] scope, and at no other
//!    time. At the scope's end every request to the exposure that is
//!    in flight is dropped, and its connection to the caller is
//!    closed.
//! 6. **The header removed.** The provider removes every header named
//!    [`diverge.network`](crate::shared::mcp::meta::KEY), in any
//!    letter case, from every request it forwards, whether to a
//!    container or to the connector. Nothing else of a request is
//!    required to be changed.
//!
//! Split by who SENDS, as everywhere else: under each request,
//! `client` is the connector's traffic and `server` the provider's.

pub mod path;
pub mod run;
pub mod url;
