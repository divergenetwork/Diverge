//! Create request data.
//!
//! What a caller hands the daemon to hold a tool another daemon holds,
//! under a name: the daemon, by its record, the route beyond it, the
//! tool as that daemon names it — once and for all, a [`Tool`], never
//! by its name — and the name. Nothing the container is
//! made from, which is the other daemon's.

mod frame;
mod tool;

pub use frame::*;
pub use tool::*;
