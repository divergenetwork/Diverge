//! Message request data.
//!
//! What a caller hands the civilization to ask an agent something: the
//! agent, what is asked — a [`Message`] of one of two kinds — and
//! whether to watch.

mod account;
mod addressee;
mod frame;
mod message;

pub use account::*;
pub use addressee::*;
pub use frame::*;
pub use message::*;
