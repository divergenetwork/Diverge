//! The server side of an expose run: what the provider sends.
//!
//! [`response`] is what comes back on channel `0`: `Exposed`, or a
//! refusal. [`channel_request`] is the one channel the provider opens,
//! the provider's half of a request, where the request named no
//! container. [`channel_response`] answers the connector's half with
//! the request's body. And the provider crate's `handle` answers the
//! request: the scope served whole, from the request to the finish.

pub mod channel_request;
pub mod channel_response;
pub mod response;
