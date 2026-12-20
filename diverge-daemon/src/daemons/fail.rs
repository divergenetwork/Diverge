//! Why no connection to a daemon could be made.

use std::fmt;

/// What [`dial`](super::dial) fails with: nowhere to dial, nothing
/// there, or a handshake that did not complete.
#[derive(Debug, Clone, PartialEq, Eq)]
pub enum Fail {
    /// The record has no address: it is not dialled until it is given
    /// one, by an edit.
    NoAddress,
    /// The address could not be dialled: it did not resolve, nothing
    /// listens there, or the upgrade was refused. The address, and why.
    Unreachable(String),
    /// The address answered and the handshake did not complete: our
    /// account's token could not be presented, the other end is not
    /// the daemon the record names, or it does not admit our account.
    Refused(String),
}

impl fmt::Display for Fail {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        match self {
            Fail::NoAddress => f.write_str("the daemon's record has no address to dial it at"),
            Fail::Unreachable(error) => write!(f, "the daemon could not be dialled: {error}"),
            Fail::Refused(error) => write!(f, "the handshake with the daemon did not complete: {error}"),
        }
    }
}

impl std::error::Error for Fail {}
