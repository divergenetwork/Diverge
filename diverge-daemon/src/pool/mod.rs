//! The connections the daemon keeps to one peer — a provider, or
//! another daemon — and which of them a request goes on.
//!
//! [`Picked`] is one connection lent for one request.
//!
//! Its own files are flattened into it, so everything is named
//! through this module and not through the file it lives in.

mod picked;

pub use picked::*;
