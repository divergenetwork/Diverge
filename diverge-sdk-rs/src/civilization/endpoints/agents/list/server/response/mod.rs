//! The list response: an agent added, changed or removed, the word
//! that the list is whole, forbidden, or a failure.
//!
//! [`Frame`] is what a response frame holds — one [`Item`] as it
//! comes to be listed, changes, or goes, the word, forbidden, or a
//! failure. An [`Item`] is an [`Agent`], or what is left of one
//! deleted that is still held on another civilization — a [`Deleted`].
//! [`Agent`] is one agent as the civilization
//! holds it — its name, its template and its number among the agents
//! made from it, who made it — its [`creator`](crate::civilization::creator)
//! — its activity, its provider, its log's length, the tools its
//! record lists and its program declares, its tags, and where it is
//! held on other civilizations — each an [`External`].

mod agent;
mod frame;

pub use agent::*;
pub use frame::*;
