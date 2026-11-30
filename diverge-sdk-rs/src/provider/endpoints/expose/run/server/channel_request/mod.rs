//! The one channel the provider opens on an expose run scope: its half
//! of a request, carrying the request's id and its head.

mod frame;

pub use frame::*;
