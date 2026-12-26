//! Examining one image in the caller's Store.
//!
//! [`list`](super::list) says which images exist; this answers one
//! of them. A caller names an image by its digest and gets the
//! listing's six fields back. Split
//! by who SENDS, as everywhere else: the ask is in [`client`], the
//! answer in [`server`].

pub mod client;
pub mod server;
