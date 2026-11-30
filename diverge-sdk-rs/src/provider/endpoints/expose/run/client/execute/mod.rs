//! Performing the exchange, rather than describing it.
//!
//! [`execute`] opens an exposure and hands back an [`Exposing`]: the
//! scope held for as long as the path is exposed, yielding every
//! request the provider forwards on it as an [`Incoming`] — its head,
//! and the means to take its [`Body`] and to give its [`Answer`].
//!
//! Its own files are flattened into it, so everything is named
//! through this module and not through the file it lives in.

mod execute;
mod exposing;
mod incoming;

pub use execute::*;
pub use exposing::*;
pub use incoming::*;
