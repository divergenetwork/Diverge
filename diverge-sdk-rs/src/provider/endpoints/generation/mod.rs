//! Saying which of an identity's connections are its own now.
//!
//! A provider serves one identity over any number of connections at
//! once, each by itself: nothing about a second connection of an
//! identity ends the first. So a client that lost every connection it
//! had — without the provider hearing of it, which is how a
//! connection is lost when a machine sleeps or a cable is pulled —
//! and connects again is served beside what it left behind: the
//! containers it ran, the paths it exposed, the listings it held, all
//! still held by connections nobody is at the other end of. A
//! generation is how the client says so. One question, one answer:
//! the client states a [`Generation`], the provider answers whether
//! it is the identity's current one, and the scope finishes.
//!
//! # The rules
//!
//! 1. **A connection is in no generation until it states one.** A
//!    connection that states none ends no other connection, and no
//!    statement of another's ends it.
//! 2. **An identity's generation is the greatest any of its
//!    connections is in.** The provider keeps nothing besides: an
//!    identity none of whose connections is in a generation has none.
//! 3. **A statement of the identity's generation, or of a greater,
//!    is taken.** The connection is in the generation it stated from
//!    then on, and the answer is
//!    [`Current`](server::response::Frame::Current). A connection's
//!    generation is the last it stated.
//! 4. **A greater ends the lesser.** Before it answers, the provider
//!    ends every other connection of the identity that is in a lesser
//!    generation: each as a connection that was lost, everything open
//!    on it ended with it.
//! 5. **A lesser is stale.** A statement of less than the identity's
//!    generation is answered
//!    [`Stale`](server::response::Frame::Stale), which carries the
//!    identity's generation; the finish follows, and the provider
//!    ends the connection that stated it. The connection is in no
//!    generation meanwhile.
//! 6. **Only an identity's own.** A statement reaches the connections
//!    of the identity that made it, and of no other.
//!
//! # What a client states
//!
//! Any number that is greater every time the client begins again
//! from no connection, and the same on every connection it makes
//! until then: a clock's reading at the moment it had none will do,
//! and so nothing has to be stored. A client answered
//! [`Stale`](server::response::Frame::Stale) knows the number to
//! exceed.
//!
//! A client states it before anything else on a connection, so that
//! nothing it opens there is beside what a lesser generation left.
//! Nothing holds it to: rule 1 is what a connection that never states
//! is under.
//!
//! [`Generation`] is the number. Split by who SENDS, as everywhere
//! else: a client states — so the statement is in [`client`] — and a
//! provider answers, so the answer is in [`server`].
//!
//! Its own file is flattened into it, so the number is named through
//! this module and not through the file it lives in.

#[allow(clippy::module_inception)]
mod generation;

pub use generation::*;

pub mod client;
pub mod server;
