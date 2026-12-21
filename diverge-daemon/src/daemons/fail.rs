//! Why no connection to a daemon could be picked.

use std::fmt;

/// What [`pick`](super::pick) fails with: nowhere to dial, or no
/// connection to give.
#[derive(Debug, Clone, PartialEq, Eq)]
pub enum Fail {
    /// The record has no address: no connection is kept to it until it
    /// is given one, by an edit.
    NoAddress,
    /// No connection to the daemon is open, and none could be made
    /// for the use. Why, in the words of whatever last failed: the
    /// address could not be dialled — it did not resolve, nothing
    /// listens there, or the upgrade was refused; the handshake did
    /// not complete — our account's token could not be presented, the
    /// other end is not the daemon the record names, or it does not
    /// admit our account; the last connection was lost; or the record
    /// is deleted.
    Down(String),
}

impl fmt::Display for Fail {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        match self {
            Fail::NoAddress => f.write_str("the daemon's record has no address to dial it at"),
            Fail::Down(why) => write!(f, "no connection to the daemon is open: {why}"),
        }
    }
}

impl std::error::Error for Fail {}
