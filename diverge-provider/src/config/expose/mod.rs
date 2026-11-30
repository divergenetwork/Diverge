//! The `expose` section of `provider.yaml`.
//!
//! One thing: the [`Expose`], the URL and the port the provider serves
//! exposures at. The section absent, the provider exposes nothing.
//!
//! Its own files are flattened into it, so everything is named
//! through this module and not through the file it lives in.

mod expose;

pub use expose::*;
