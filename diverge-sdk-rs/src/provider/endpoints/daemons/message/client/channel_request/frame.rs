//! What a client's channel request frame carries for a message.

use std::fmt;

use crate::wire::decode::Decode;
use crate::wire::encode::{Encode, Writer};

/// What a caller asks a provider for while a message is open: the one
/// thing, that it stops.
///
/// | tag | asks for |
/// |-----|----------|
/// | `0` | [`Cancel`](Self::Cancel) |
#[derive(Debug, Clone, Copy, PartialEq, Eq, Hash)]
pub enum Frame {
    /// Stop the message. Tag `0`.
    ///
    /// Carries nothing — the variant is bare. It is the scope's cancel,
    /// as [`cancel`](crate::wire::cancel) states one:
    ///
    /// 1. It needs no room, and never waits.
    /// 2. The provider acts on it where it arrives: it stops delivering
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

impl Encode for Frame {
    /// Nothing can fail: the frame is one byte.
    type Error = std::convert::Infallible;

    fn encode(&self, out: &mut Writer<'_>) -> Result<(), Self::Error> {
        match self {
            Frame::Cancel => {
                out.extend_from_slice(&[CANCEL]);
                Ok(())
            }
        }
    }
}

impl Decode<'_> for Frame {
    /// Two ways to fail: nothing, or a tag that is not the one.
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
#[derive(Debug)]
pub enum FrameError {
    /// No bytes at all, so not even a tag.
    Empty,
    /// A tag that is not this frame's one.
    UnknownTag(u8),
}

impl fmt::Display for FrameError {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        match self {
            FrameError::Empty => f.write_str("message channel request frame is empty"),
            FrameError::UnknownTag(tag) => write!(f, "unknown message channel request tag {tag}"),
        }
    }
}

impl std::error::Error for FrameError {}
