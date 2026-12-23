//! The list response: an agent added, changed or removed, the
//! word that the list is whole, forbidden, or a failure.
//!
//! [`Frame`] is what a response frame holds — one [`Agent`] as it
//! comes to be listed, changes, or goes, the word, forbidden, or a
//! failure. [`Agent`] is what one agent is.

mod agent;
mod frame;

pub use agent::*;
pub use frame::*;
