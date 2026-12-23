//! What a server's response frame carries for an accounts agents renew.

use serde::Serialize;
use std::fmt;

use crate::wire::decode::Decode;
use crate::wire::encode::{Encode, Writer};
use crate::shared::error::Error;
use super::super::super::super::Lease;

/// A renew's answer: renewed, none such, forbidden, or a failure.
///
/// One question and one reply: exactly one of these per scope, before
/// the finish that ends it. A payload leads with one byte saying
/// which, and the rest is that variant's own JSON, where it has any.
///
/// # Forbidden
///
/// [`Forbidden`](Self::Forbidden) is an answer every endpoint has: the
/// account the request is served for holds no grant allowing what the
/// request asks over what it names, and nothing changed. See
/// [`grant`](crate::civilization::grant).
///
/// # As JSON
///
/// For a client that prints what the civilization answered: the variant,
/// snake case, over its payload — `{"error":…}` — and a bare variant
/// the string alone — `"not_found"`. The wire is the tag byte and the
/// payload, never this.
#[derive(Debug, Clone, PartialEq, Serialize)]
#[derive(schemars::JsonSchema)]
#[serde(rename_all = "snake_case")]
pub enum Frame {
    /// The lease is renewed, and is when it now ends. Tag `0`.
    Renewed(Lease),
    /// The account holds no such agent, or no account is the one
    /// named; nothing changed. Tag `1`.
    NotFound,
    /// The account the request is served for holds no grant allowing
    /// it; nothing changed. Tag `2`.
    Forbidden,
    /// A failure; nothing changed. See
    /// [`shared::error::Error`](crate::shared::error::Error) for why it
    /// says so little. Tag `3`.
    Error(Error),
}

/// Tag for [`Frame::Renewed`].
const RENEWED: u8 = 0;

/// Tag for [`Frame::NotFound`].
const NOT_FOUND: u8 = 1;

/// Tag for [`Frame::Forbidden`].
const FORBIDDEN: u8 = 2;

/// Tag for [`Frame::Error`].
const ERROR: u8 = 3;

/// A tag, and the variant's own JSON where it has any.
impl Encode for Frame {
    /// The ordinary JSON failure. The bare answers cannot fail.
    type Error = serde_json::Error;

    // Spelled out rather than `Self::Error`: this enum has a variant
    // called `Error`, so the associated type is ambiguous by that name.
    fn encode(&self, out: &mut Writer<'_>) -> Result<(), serde_json::Error> {
        match self {
            Frame::Renewed(item) => {
                out.extend_from_slice(&[RENEWED]);
                serde_json::to_writer(out, item)
            }
            Frame::NotFound => {
                out.extend_from_slice(&[NOT_FOUND]);
                Ok(())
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
    /// Three ways to fail, and only JSON is one of them.
    type Error = FrameError;

    // Spelled out for the same reason as `encode` above.
    fn decode(bytes: &[u8]) -> Result<Self, FrameError> {
        let (tag, rest) = bytes.split_first().ok_or(FrameError::Empty)?;
        match *tag {
            RENEWED => serde_json::from_slice(rest).map(Frame::Renewed).map_err(FrameError::Renewed),
            NOT_FOUND => Ok(Frame::NotFound),
            FORBIDDEN => Ok(Frame::Forbidden),
            ERROR => Error::decode(rest).map(Frame::Error).map_err(FrameError::Error),
            tag => Err(FrameError::UnknownTag(tag)),
        }
    }
}

/// A an accounts agents renew response frame that could not be read.
#[derive(Debug)]
pub enum FrameError {
    /// No bytes at all, so not even a tag.
    Empty,
    /// A tag that is none of this frame's.
    UnknownTag(u8),
    /// The renewed did not parse.
    Renewed(serde_json::Error),
    /// The error did not parse.
    Error(serde_json::Error),
}

impl fmt::Display for FrameError {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        match self {
            FrameError::Empty => f.write_str("an accounts agents renew response frame is empty"),
            FrameError::UnknownTag(tag) => write!(f, "unknown an accounts agents renew response frame tag {tag}"),
            FrameError::Renewed(error) => write!(f, "an accounts agents renew renewed did not parse: {error}"),
            FrameError::Error(error) => write!(f, "an accounts agents renew error did not parse: {error}"),
        }
    }
}

impl std::error::Error for FrameError {
    fn source(&self) -> Option<&(dyn std::error::Error + 'static)> {
        match self {
            FrameError::Renewed(error) => Some(error),
            FrameError::Error(error) => Some(error),
            FrameError::Empty | FrameError::UnknownTag(_) => None,
        }
    }
}
