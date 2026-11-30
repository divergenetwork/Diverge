//! What a client's channel request frame carries on an expose run
//! scope.

use std::fmt;

use crate::wire::decode::Decode;
use crate::wire::encode::{Encode, Writer};

/// What the connector asks the provider for while it exposes.
///
/// A payload leads with one byte saying which, and the rest is that
/// variant's own bytes.
///
/// | tag | asks for |
/// |-----|----------|
/// | `0` | [`Request`](Self::Request) |
/// | `1` | [`Cancel`](Self::Cancel) |
#[derive(Debug, Clone, Copy, PartialEq, Eq, Hash)]
pub enum Frame {
    /// The connector's half of a request the provider forwarded,
    /// quoting its id. Tag `0`.
    ///
    /// The id follows the tag as four bytes, big-endian. What comes
    /// back on the channel is the request's body — its `Body` frames,
    /// then its `End` — and then the finish; a finish that no `End`
    /// precedes is the caller gone. An id that names no request in
    /// flight, or one whose half is open already, is finished at once
    /// with no response. See [`run`](super::super::super).
    Request(u32),
    /// Cancel the exposure. Tag `1`.
    ///
    /// Carries nothing. It is the scope's cancel, as
    /// [`cancel`](crate::wire::cancel) states one: it needs no room,
    /// the provider acts on it where it arrives, and this channel is
    /// answered with a bare finish; the scope finishes, the exposure
    /// ends, and every request in flight on it is dropped.
    Cancel,
}

/// Tag for [`Frame::Request`].
const REQUEST: u8 = 0;

/// Tag for [`Frame::Cancel`].
const CANCEL: u8 = 1;

/// The bytes an id occupies.
const REQUEST_ID_LEN: usize = 4;

/// What the request says of cancels: [`Frame::Cancel`] ends its scope,
/// and none of its channels is cancelled apart from it.
pub const CANCELS: crate::wire::cancel::Cancels = crate::wire::cancel::Cancels::scope(CANCEL);

impl Encode for Frame {
    /// [`Infallible`](std::convert::Infallible): known bytes.
    type Error = std::convert::Infallible;

    fn encode(&self, out: &mut Writer<'_>) -> Result<(), Self::Error> {
        match self {
            Frame::Request(request_id) => {
                out.extend_from_slice(&[REQUEST]);
                out.extend_from_slice(&request_id.to_be_bytes());
            }
            Frame::Cancel => out.extend_from_slice(&[CANCEL]),
        }
        Ok(())
    }
}

impl Decode<'_> for Frame {
    /// Three ways to fail.
    type Error = FrameError;

    fn decode(bytes: &[u8]) -> Result<Self, Self::Error> {
        let (tag, rest) = bytes.split_first().ok_or(FrameError::Empty)?;
        match *tag {
            REQUEST => <[u8; REQUEST_ID_LEN]>::try_from(rest)
                .map(|id| Frame::Request(u32::from_be_bytes(id)))
                .map_err(|_| FrameError::Length(rest.len())),
            CANCEL => Ok(Frame::Cancel),
            tag => Err(FrameError::UnknownTag(tag)),
        }
    }
}

/// An expose run channel request that could not be read.
#[derive(Debug, Clone, Copy, PartialEq, Eq, Hash)]
pub enum FrameError {
    /// No bytes at all, so not even a tag.
    Empty,
    /// A tag that is neither of this frame's two.
    UnknownTag(u8),
    /// The request id was not four bytes.
    Length(usize),
}

impl fmt::Display for FrameError {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        match self {
            FrameError::Empty => f.write_str("expose run channel request frame is empty"),
            FrameError::UnknownTag(tag) => write!(f, "unknown expose run channel request tag {tag}"),
            FrameError::Length(length) => write!(f, "expose run request id is {length} bytes, not {REQUEST_ID_LEN}"),
        }
    }
}

impl std::error::Error for FrameError {}
