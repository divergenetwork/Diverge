//! Grants over tools.
//!
//! What a tool template may ask over tools
//! and the tools running from them, in the shapes
//! [`permission`](crate::shared::permission) states: [`Over`], the
//! actions over those that exist, reaching all, the agent's attached ones, those listed, or by tags; and
//! [`Permission`], one grant's worth of them, or of tagging. There is
//! nothing to make: a tool comes to be by an agent's
//! registration, which no grant over this kind allows or refuses. The
//! daemon's grants over tools are made of the same
//! [`Over`].

mod key;
mod listed;
mod over;
mod permission;
mod within;

pub use key::*;
pub use listed::*;
pub use over::*;
pub use permission::*;
pub use within::*;
