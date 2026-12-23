//! The server side of a connect: what the civilization sends.
//!
//! [`response`] is the one answer on the scope's main stream;
//! [`channel_response`] is what answers each channel the client opens;
//! [`channel_request`] is what the civilization opens itself, over a connect
//! held for an agent: a message the tool sends that agent, and the
//! word that its watch is wanted no more.

pub mod channel_request;
pub mod channel_response;
pub mod response;
