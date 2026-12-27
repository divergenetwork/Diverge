//! Whether a request may be served: the caller's authorizer, asked.
//!
//! Every account, every agent template and every tool template names one
//! [`Authorizer`](diverge_sdk::civilization::authorizer::Authorizer), and
//! the rules of one are stated there. What the civilization does about
//! them is here. [`authorize`] is the one step every request passes
//! before it is relayed or served. [`fit`] and [`name`] are the check
//! made where an authorizer is named, before the transaction that names
//! it and inside it; [`settle`] is what follows once that transaction,
//! or one that names it no more, has committed. [`owned`] is whether an
//! authorizer is one of an agent's own tools, which that agent's program
//! may not declare a tool under.
//!
//! Which tool each names is kept in
//! [`store::tools::named`](crate::store::tools::named), and holds the
//! tool as an agent attached to it does.
//!
//! Its own files are flattened into it, so everything is named through
//! this module and not through the file it lives in.

mod authorize;
mod fit;
mod name;
mod owned;
mod settle;

pub use authorize::*;
pub use fit::*;
pub use name::*;
pub use owned::*;
pub use settle::*;
