//! The client side of a read: what the server sends.
//!
//! [`request`] asks — one file, once — and [`channel_request`] is the
//! one channel opened on the scope: its cancel.
//!
//! There is no `channel_response`: a read is one question, and nothing
//! is asked back on it.
//!
//! # And a way to use it
//!
//! [`execute`] performs the exchange rather than describing it: hand
//! it the [`Handle`](crate::wire::client::handle::Handle) to the proxy and
//! the path, and get back the file's bytes as a stream. Every other
//! module here is types only, and this one still is unless the
//! provider's server was asked for — the same bargain
//! [`server`](crate::wire::server) makes.

/// The one channel a client opens on the scope: its cancel.
pub mod channel_request;
pub mod request;

pub mod execute;
