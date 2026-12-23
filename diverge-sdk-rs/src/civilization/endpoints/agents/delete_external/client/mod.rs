//! The client side of an agents delete_external: what a client sends.
//!
//! [`request`] is the whole of what goes on the wire; [`execute`]
//! performs the exchange.

pub mod request;

pub mod execute;
