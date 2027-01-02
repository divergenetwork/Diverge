//! Exposures: a tool's frontend or API at a public URL, served here.
//!
//! What is to be exposed is named on a tool template — its
//! [`expose`](diverge_sdk::civilization::expose) — and what the civilization does about it is
//! here. [`check`] is what a list of entries is held to where it is named.
//! A tool is given its paths as it is made, by [`claim`], and has them on
//! record until its delete. [`serve`] is one HTTP request to the
//! civilization's port: the tool whose path it is for is found by the
//! record, and the request sent through the tool's
//! door, as a frontend request or an API request of the civilization's own
//! clients is — the tool started if it is down, and held up for the
//! request. [`shown`] is what a get and a list of the tool say of it.
//! Nothing is kept of an exposure but the record.
//!
//! The rules are stated once, on
//! [`expose`](diverge_sdk::civilization::expose), and each is kept by the
//! function its number is cited in.
//!
//! Its own files are flattened into it, so everything is named
//! through this module and not through the file it lives in.

mod check;
mod claim;
mod forward;
mod serve;
mod shown;

pub use check::*;
pub use claim::*;
pub use serve::*;
pub use shown::*;
