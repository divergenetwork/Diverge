//! The client side of an expose url: what the connector sends.
//!
//! [`request`] is the whole of what goes on the wire, and it carries
//! nothing. [`execute`] performs the exchange: hand it a
//! [`Handle`](crate::wire::client::handle::Handle), get the base URL
//! back.

pub mod request;

pub mod execute;
