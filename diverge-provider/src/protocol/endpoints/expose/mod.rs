//! The two expose endpoints, served: the base URL of the caller's
//! identity, and the exposure of one path beneath it.
//!
//! [`url`] answers the base URL the provider's
//! [`Exposures`](crate::protocol::exposures::Exposures) gives the
//! caller. [`run`] keeps one path of the caller's in the exposures for
//! as long as its scope is open, and pairs the halves of every request
//! forwarded on it. Neither serves HTTP: what arrives at an exposure
//! is the provider's own listener's to forward, which finds the
//! exposure in the same [`Exposures`](crate::protocol::exposures::Exposures).

pub mod run;
pub mod url;
