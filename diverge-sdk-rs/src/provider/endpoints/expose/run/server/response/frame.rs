//! What a server's response frame carries for an expose run.

use std::fmt;

use crate::shared::error::Error;
use crate::wire::decode::Decode;
use crate::wire::encode::{Encode, Writer};

/// An expose run's answer: the path exposed, and then nothing for as
/// long as the scope lives — or a refusal.
///
/// A payload leads with one byte saying which — `0` for
/// [`Exposed`](Self::Exposed), `1` for [`Error`](Self::Error), `2` for
/// [`Unsupported`](Self::Unsupported), `3` for
/// [`AlreadyExposed`](Self::AlreadyExposed) — and the rest is the
/// error's JSON for `Error`, and nothing for the others.
///
/// | the scope | means |
/// |-----------|-------|
/// | exposed, then nothing, and stays open | the path is exposed; every request to it is forwarded |
/// | unsupported, then a finish | it is not: the provider does not expose |
/// | already exposed, then a finish | it is not: the caller's identity exposes that path already |
/// | an error, then a finish | it is not: the path is not valid, or the container is not one the caller may name |
/// | a finish, after exposed | the exposure is over — the cancel, the connection, or the container's run |
#[derive(Debug, Clone, PartialEq)]
pub enum Frame {
    /// The path is exposed, from this response to the scope's finish.
    /// Tag `0`. Carries nothing.
    Exposed,
    /// A refusal in the provider's words. Tag `1`.
    ///
    /// Sent first and alone, and the finish follows it: nothing is
    /// exposed. `{"kind":"invalid"}` for a path that is not valid and
    /// for a container that is an agent's; `{"kind":"missing"}` for a
    /// container the caller is not running, and alike for an id under
    /// which nothing runs.
    Error(Error),
    /// Refused: the provider does not state the
    /// [`expose`](crate::provider::endpoints::info::server::response::Capabilities::expose)
    /// capability. Tag `2`.
    ///
    /// Carries nothing. Sent first and alone, and the finish follows
    /// it.
    Unsupported,
    /// Refused: the caller's identity exposes this path already, on
    /// this connection or on another. Tag `3`.
    ///
    /// Carries nothing. Sent first and alone, and the finish follows
    /// it: the exposure that is open is not changed.
    AlreadyExposed,
}

/// Tag for [`Frame::Exposed`].
const EXPOSED: u8 = 0;

/// Tag for [`Frame::Error`].
const ERROR: u8 = 1;

/// Tag for [`Frame::Unsupported`].
const UNSUPPORTED: u8 = 2;

/// Tag for [`Frame::AlreadyExposed`].
const ALREADY_EXPOSED: u8 = 3;

impl Encode for Frame {
    /// The ordinary JSON failure.
    type Error = serde_json::Error;

    // Spelled out rather than `Self::Error`: this enum has a variant
    // called `Error`, so the associated type is ambiguous by that name.
    fn encode(&self, out: &mut Writer<'_>) -> Result<(), serde_json::Error> {
        match self {
            Frame::Exposed => {
                out.extend_from_slice(&[EXPOSED]);
                Ok(())
            }
            Frame::Error(error) => {
                out.extend_from_slice(&[ERROR]);
                error.encode(out)
            }
            Frame::Unsupported => {
                out.extend_from_slice(&[UNSUPPORTED]);
                Ok(())
            }
            Frame::AlreadyExposed => {
                out.extend_from_slice(&[ALREADY_EXPOSED]);
                Ok(())
            }
        }
    }
}

impl Decode<'_> for Frame {
    /// Three ways to fail.
    type Error = FrameError;

    // Spelled out for the same reason as `encode` above.
    fn decode(bytes: &[u8]) -> Result<Self, FrameError> {
        let (tag, rest) = bytes.split_first().ok_or(FrameError::Empty)?;
        match *tag {
            EXPOSED => Ok(Frame::Exposed),
            ERROR => Error::decode(rest).map(Frame::Error).map_err(FrameError::Error),
            UNSUPPORTED => Ok(Frame::Unsupported),
            ALREADY_EXPOSED => Ok(Frame::AlreadyExposed),
            tag => Err(FrameError::UnknownTag(tag)),
        }
    }
}

/// An expose run response frame that could not be read.
#[derive(Debug)]
pub enum FrameError {
    /// No bytes at all, so not even a tag.
    Empty,
    /// A tag that is none of this frame's four.
    UnknownTag(u8),
    /// The error did not parse.
    Error(serde_json::Error),
}

impl fmt::Display for FrameError {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        match self {
            FrameError::Empty => f.write_str("expose run response frame is empty"),
            FrameError::UnknownTag(tag) => write!(f, "unknown expose run response frame tag {tag}"),
            FrameError::Error(error) => write!(f, "expose run error did not parse: {error}"),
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
