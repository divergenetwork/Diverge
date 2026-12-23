//! What a server's channel response frame carries for a hold.

use std::fmt;

use crate::shared::error::Error;
use crate::wire::decode::Decode;
use crate::wire::encode::{Encode, Writer};

/// The answer to a
/// [`Hold`](super::super::super::client::channel_request::Frame::Hold):
/// exactly one frame, then nothing until the channel's finish.
///
/// A payload leads with one byte saying which — `0` for
/// [`Held`](Self::Held), which carries nothing; `1` for
/// [`Error`](Self::Error), which carries its JSON after it. The rules:
///
/// 1. **`Held` is the tool running, and held.** The civilization sends it
///    once the tool's container is up, started for the hold where it
///    was down. From it to the channel's finish the tool is held as a
///    tool is by an agent of its own civilization's that holds its tools:
///    nothing stops it for want of use.
/// 2. **`Error` is nothing held.** The tool could not be started. The
///    finish follows it, and whoever still wants the tool held asks
///    again.
/// 3. **The finish is the hold's end**, whoever ended it: the client,
///    by the hold's cancel; or the civilization by itself, the tool's run
///    having ended under the hold. A finish with nothing before it is
///    a hold the civilization did not serve.
#[derive(Debug, Clone, PartialEq)]
pub enum Frame {
    /// The tool runs and is held: rule 1. Tag `0`.
    Held,
    /// The tool could not be started, and nothing is held: rule 2. Tag
    /// `1`. See [`shared::error::Error`](crate::shared::error::Error)
    /// for why it says so little.
    Error(Error),
}

/// Tag for [`Frame::Held`].
const HELD: u8 = 0;

/// Tag for [`Frame::Error`].
const ERROR: u8 = 1;

/// A tag, and — for the error alone — that variant's own JSON.
impl Encode for Frame {
    /// The ordinary JSON failure. `Held` cannot fail.
    type Error = serde_json::Error;

    // Spelled out rather than `Self::Error`: this enum has a variant
    // called `Error`, so the associated type is ambiguous by that name.
    fn encode(&self, out: &mut Writer<'_>) -> Result<(), serde_json::Error> {
        match self {
            Frame::Held => {
                out.extend_from_slice(&[HELD]);
                Ok(())
            }
            Frame::Error(error) => {
                out.extend_from_slice(&[ERROR]);
                error.encode(out)
            }
        }
    }
}

impl Decode<'_> for Frame {
    /// Three ways to fail, and only one of them is JSON.
    type Error = FrameError;

    // Spelled out for the same reason as `encode` above.
    fn decode(bytes: &[u8]) -> Result<Self, FrameError> {
        let (tag, rest) = bytes.split_first().ok_or(FrameError::Empty)?;
        match *tag {
            HELD => Ok(Frame::Held),
            ERROR => Error::decode(rest).map(Frame::Error).map_err(FrameError::Error),
            tag => Err(FrameError::UnknownTag(tag)),
        }
    }
}

/// A hold's answer that could not be read.
#[derive(Debug)]
pub enum FrameError {
    /// No bytes at all, so not even a tag.
    Empty,
    /// A tag that is neither of this frame's two.
    UnknownTag(u8),
    /// The error did not parse.
    Error(serde_json::Error),
}

impl fmt::Display for FrameError {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        match self {
            FrameError::Empty => f.write_str("tools connect hold response frame is empty"),
            FrameError::UnknownTag(tag) => write!(f, "unknown tools connect hold response frame tag {tag}"),
            FrameError::Error(error) => write!(f, "tools connect hold error did not parse: {error}"),
        }
    }
}

impl std::error::Error for FrameError {
    fn source(&self) -> Option<&(dyn std::error::Error + 'static)> {
        match self {
            FrameError::Error(error) => Some(error),
            FrameError::Empty | FrameError::UnknownTag(_) => None,
        }
    }
}
