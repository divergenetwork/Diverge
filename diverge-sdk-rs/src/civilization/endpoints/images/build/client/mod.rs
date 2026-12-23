//! The client side of an image build: what a client sends.
//!
//! [`request`] opens the scope, and [`channel_request`] is the one
//! channel a client opens on it: its cancel. A client asks and then
//! listens; it has nothing else to send, so there is no `response` here
//! the way there is on the other side.
//!
//! # And a way to use it
//!
//! [`execute`] performs the exchange rather than describing it: hand it
//! a [`Handle`](crate::wire::client::handle::Handle) and the request,
//! and read the build's output and its result off the stream it hands
//! back.

/// The one channel a client opens on the scope: its cancel.
pub mod channel_request;
pub mod request;

pub mod execute;
