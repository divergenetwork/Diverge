//! Edit request data.
//!
//! What a caller hands the civilization to change an agent: which agent, and
//! the [`Patch`](crate::civilization::patch::Patch) to its [`Editable`]
//! members — its name and its tools.

mod editable;
mod frame;
mod listing;

pub use editable::*;
pub use frame::*;
pub use listing::*;
