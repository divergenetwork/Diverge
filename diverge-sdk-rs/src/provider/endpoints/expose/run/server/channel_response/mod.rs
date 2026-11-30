//! What the provider answers the connector's half of a request with:
//! the request's body, one frame per channel response. See [`Frame`].

mod frame;

pub use frame::*;
