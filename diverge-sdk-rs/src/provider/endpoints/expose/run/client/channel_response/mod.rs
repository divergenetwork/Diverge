//! What the connector answers the provider's half of a request with:
//! the response, one frame per channel response. See [`Frame`].

mod frame;

pub use frame::*;
