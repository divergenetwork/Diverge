//! The client side of a volume read: what a client sends.
//!
//! [`request`] opens the scope, and [`channel_request`] is the one
//! channel a client opens on it: its cancel. A client asks and then
//! listens; it has nothing else to send, so there is no `response` here
//! the way there is on the other side.
//!
//! # And a way to use it
//!
//! [`execute`] performs the exchange rather than describing it:
//! hand it a [`Handle`](crate::wire::client::handle::Handle) and a
//! [`request::Frame`], get the file's bytes as a stream.
//!
//! Every other module in [`endpoints`](crate::provider::endpoints) is types only,
//! and this one still is unless a caller asked for the half of the
//! crate that can hold a socket — the same bargain
//! [`client`](crate::wire::client) itself makes.

/// The one channel a client opens on the scope: its cancel.
pub mod channel_request;
pub mod request;

pub mod execute;
