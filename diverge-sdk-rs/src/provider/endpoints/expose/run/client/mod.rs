//! The client side of an expose run: what the connector sends.
//!
//! [`request`] opens the scope. [`channel_request`] is what the
//! connector opens on it: its half of each request, and the cancel.
//! [`channel_response`] answers the channel the provider opens, the
//! provider's half of each request, with the response.
//!
//! # And a way to use it
//!
//! [`execute`] performs the exchange rather than describing it: hand
//! it a [`Handle`](crate::wire::client::handle::Handle) and the
//! request, and what comes back is the exposure, held, yielding each
//! request the provider forwards.

pub mod channel_request;
pub mod channel_response;
pub mod request;

pub mod execute;
