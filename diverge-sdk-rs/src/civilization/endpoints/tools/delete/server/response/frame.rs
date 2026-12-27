//! What a server's response frame carries for a delete.

use serde::Serialize;
use std::fmt;

use crate::civilization::key;
use crate::shared::error::Error;
use crate::wire::decode::Decode;
use crate::wire::encode::{Encode, Writer};

/// A delete's answer: the tool is deleted, no tool is the one named,
/// agents have it, or a failure.
///
/// It is one question and one reply, so there is exactly one of
/// these per scope, before the finish that ends it. A payload leads
/// with one byte saying which:
/// `0` for [`Deleted`](Self::Deleted),
/// `1` for [`NotFound`](Self::NotFound),
/// `2` for [`InUse`](Self::InUse),
/// `3` for [`Forbidden`](Self::Forbidden),
/// `4` for [`Error`](Self::Error).
/// Only [`InUse`](Self::InUse) and the error carry anything after it.
///
/// # Answers, and one failure
///
/// [`NotFound`](Self::NotFound) and [`InUse`](Self::InUse) are ANSWERS:
/// the civilization looked, and no tool of the caller's is the one
/// named, or the agents named have it, and nothing is retried: the
/// caller has the wrong tool, or asks again once none of them has it.
/// An [`Error`](Self::Error) is the absence of an answer: the civilization
/// could not make the change, for whatever reason it knows.
///
/// # Forbidden
///
/// [`Forbidden`](Self::Forbidden) is an answer every endpoint has: the
/// account the request is served for — the connection's — or the tool
/// the request came from holds no grant allowing
/// what the request asks over what it names, and nothing changed. Where
/// the answer is a stream it comes as an error does: exactly one, with
/// nothing before it, then the finish. Nothing is retried. See
/// [`grant`](crate::civilization::grant).
///
/// # As JSON
///
/// For a client that prints what the civilization answered: the variant,
/// snake case, over its payload — `{"found":…}`, `{"error":…}` — and
/// a bare variant the string alone — `"not_found"`. The wire is the
/// tag byte and the payload, never this.
#[derive(Debug, Clone, PartialEq, Serialize)]
#[derive(schemars::JsonSchema)]
#[serde(rename_all = "snake_case")]
pub enum Frame {
    /// The tool is deleted. Tag `0`.
    Deleted,
    /// No tool of the caller's is the one named; nothing changed. Tag `1`.
    NotFound,
    /// The agents named here have the tool, by their declaring it or
    /// their records listing it; nothing changed. Tag `2`, then
    /// `{"agents":[…]}`.
    InUse {
        /// The agents that have it, in the order they came to: at
        /// least one.
        agents: Vec<key::Agent>,
    },
    /// The account the request is served for holds no grant allowing
    /// it; nothing changed. Tag `3`.
    Forbidden,
    /// A failure. Tag `4`.
    ///
    /// The tool is as it was. See
    /// [`shared::error::Error`](crate::shared::error::Error)
    /// for why it says so little.
    Error(Error),
}

/// Tag for [`Frame::Deleted`].
const DELETED: u8 = 0;

/// Tag for [`Frame::NotFound`].
const NOT_FOUND: u8 = 1;

/// Tag for [`Frame::InUse`].
const IN_USE: u8 = 2;

/// Tag for [`Frame::Forbidden`].
const FORBIDDEN: u8 = 3;

/// Tag for [`Frame::Error`].
const ERROR: u8 = 4;

/// What follows the `InUse` tag, as JSON.
#[derive(Serialize, serde::Deserialize)]
struct Having<T> {
    /// The agents.
    agents: T,
}

/// A tag, and what the two answers that carry anything carry, as JSON.
impl Encode for Frame {
    /// The ordinary JSON failure. The bare answers cannot fail.
    type Error = serde_json::Error;

    // Spelled out rather than `Self::Error`: this enum has a variant
    // called `Error`, so the associated type is ambiguous by that name.
    fn encode(&self, out: &mut Writer<'_>) -> Result<(), serde_json::Error> {
        match self {
            Frame::Deleted => {
                out.extend_from_slice(&[DELETED]);
                Ok(())
            }
            Frame::NotFound => {
                out.extend_from_slice(&[NOT_FOUND]);
                Ok(())
            }
            Frame::InUse { agents } => {
                out.extend_from_slice(&[IN_USE]);
                serde_json::to_writer(out, &Having { agents })
            }
            Frame::Forbidden => {
                out.extend_from_slice(&[FORBIDDEN]);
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
            DELETED => Ok(Frame::Deleted),
            NOT_FOUND => Ok(Frame::NotFound),
            IN_USE => serde_json::from_slice::<Having<Vec<key::Agent>>>(rest)
                .map(|having| Frame::InUse { agents: having.agents })
                .map_err(FrameError::InUse),
            FORBIDDEN => Ok(Frame::Forbidden),
            ERROR => Error::decode(rest).map(Frame::Error).map_err(FrameError::Error),
            tag => Err(FrameError::UnknownTag(tag)),
        }
    }
}

/// A delete response frame that could not be read.
#[derive(Debug)]
pub enum FrameError {
    /// No bytes at all, so not even a tag.
    Empty,
    /// A tag that is none of this frame's five.
    UnknownTag(u8),
    /// The agents that have the tool did not parse.
    InUse(serde_json::Error),
    /// The error did not parse.
    Error(serde_json::Error),
}

impl fmt::Display for FrameError {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        match self {
            FrameError::Empty => f.write_str("tools delete response frame is empty"),
            FrameError::UnknownTag(tag) => write!(f, "unknown tools delete response frame tag {tag}"),
            FrameError::InUse(error) => write!(f, "tools delete agents that have the tool did not parse: {error}"),
            FrameError::Error(error) => write!(f, "tools delete error did not parse: {error}"),
        }
    }
}

impl std::error::Error for FrameError {
    fn source(&self) -> Option<&(dyn std::error::Error + 'static)> {
        match self {
            FrameError::InUse(error) | FrameError::Error(error) => Some(error),
            FrameError::Empty | FrameError::UnknownTag(_) => None,
        }
    }
}
