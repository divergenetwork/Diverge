//! The channels a client opens on a connect scope: the disconnect, the
//! five MCP exchanges, and a hold with its cancel.

mod frame;

pub use frame::*;
