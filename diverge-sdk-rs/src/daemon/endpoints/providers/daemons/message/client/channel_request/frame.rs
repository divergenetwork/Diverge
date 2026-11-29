//! What a client's channel request frame carries on a message scope.

use std::fmt;

use crate::wire::decode::Decode;
use crate::wire::encode::{Encode, Writer};

/// What a client asks the daemon for while a message is open.
///
/// A payload leads with one byte saying which, and the rest is that
/// variant's own bytes.
///
/// | tag | asks for |
/// |-----|----------|
/// | `0` | [`Cancel`](Self::Cancel) |
///
/// One: the scope's cancel.
#[derive(Debug, Clone, Copy, PartialEq, Eq, Hash)]
pub enum Frame {
    /// Stop the message. Tag `0`.
    ///
    /// Carries nothing — the variant is bare. It is the scope's cancel,
    /// as [`cancel`](crate::wire::cancel) states one:
    ///
    /// 1. It needs no room, and never waits.
    /// 2. The daemon acts on it where it arrives: it stops delivering
    ///    the message if it has not delivered it, and sends nothing
    ///    more in the scope but this channel's finish, bare, and the
    ///    scope's finish.
    /// 3. Nothing says whether the message was stopped or had already
    ///    been delivered: a cancelled scope ends with its finishes
    ///    either way.
    /// 4. A cancel of a scope that has finished changes nothing; a
    ///    second cancel changes nothing either.
    /// 5. A client that lets go of the scope's answer before its
    ///    finish sends it by itself.
    Cancel,
}

/// Tag for [`Frame::Cancel`].
const CANCEL: u8 = 0;

/// What the request says of cancels: [`Frame::Cancel`] ends its scope,
/// and none of its channels is cancelled apart from it.
pub const CANCELS: crate::wire::cancel::Cancels = crate::wire::cancel::Cancels::scope(CANCEL);

/// One byte, laid out by hand. One tag is not a shape a format would
/// help with.
impl Encode for Frame {
    /// [`Infallible`](std::convert::Infallible): a known byte.
    type Error = std::convert::Infallible;

    fn encode(&self, out: &mut Writer<'_>) -> Result<(), Self::Error> {
        match self {
            Frame::Cancel => out.extend_from_slice(&[CANCEL]),
        }
        Ok(())
    }
}

impl Decode<'_> for Frame {
    /// Two ways to fail, and neither of them is a parse.
    type Error = FrameError;

    fn decode(bytes: &[u8]) -> Result<Self, Self::Error> {
        let (tag, _) = bytes.split_first().ok_or(FrameError::Empty)?;
        match *tag {
            CANCEL => Ok(Frame::Cancel),
            tag => Err(FrameError::UnknownTag(tag)),
        }
    }
}

/// A message channel request that could not be read.
///
/// Anything after the tag is ignored rather than refused: nothing is
/// defined to follow one, and leaving room for it is cheaper than
/// rejecting a request whose whole meaning already arrived.
#[derive(Debug, Clone, Copy, PartialEq, Eq, Hash)]
pub enum FrameError {
    /// No bytes at all, so not even a tag.
    Empty,
    /// A tag that is not this frame's one.
    UnknownTag(u8),
}

impl fmt::Display for FrameError {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        match self {
            FrameError::Empty => f.write_str("providers message channel request frame is empty"),
            FrameError::UnknownTag(tag) => write!(f, "unknown providers message channel request tag {tag}"),
        }
    }
}

impl std::error::Error for FrameError {}
