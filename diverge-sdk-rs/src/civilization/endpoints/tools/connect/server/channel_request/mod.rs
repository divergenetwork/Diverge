//! What the civilization asks on a connect: the two channels it opens.
//!
//! [`Frame`] is a message the tool sends the agent the connect is held
//! for, and the word that such a message's watch is wanted no more. A
//! connect that states no agent is asked neither: see the rules of
//! [`tools::connect`](crate::civilization::endpoints::tools::connect).

mod frame;

pub use frame::*;
