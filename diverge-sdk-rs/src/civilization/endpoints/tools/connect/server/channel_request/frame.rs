//! What a server's channel request frame carries on a connect.

use std::fmt;

use serde::{Deserialize, Serialize};

use crate::civilization::endpoints::agents::message::client::request;
use crate::shared::mcp::attestation::AccountAgent;
use crate::wire::decode::Decode;
use crate::wire::encode::{Encode, Writer};

/// What the civilization that runs a tool asks, over a connect held for an
/// agent, of the civilization that holds it.
///
/// A payload leads with one byte saying which, and JSON follows it.
///
/// | tag | asks | answered by |
/// |-----|------|-------------|
/// | `0` | [`Message`](Self::Message) | what an [`agents::message`](crate::civilization::endpoints::agents::message) answers, frame for frame, then the finish |
/// | `1` | [`MessageCancel`](Self::MessageCancel) | a bare finish |
#[derive(Debug, Clone, PartialEq)]
pub enum Frame {
    /// The tool asks the agent something. Tag `0`.
    Message(Message),
    /// The tool wants no more of a message's watch. Tag `1`.
    MessageCancel(MessageCancel),
}

/// One thing a tool asks the agent a connect is held for: an
/// [`agents::message`](crate::civilization::endpoints::agents::message)
/// request, put by the tool's own container to the civilization that runs it
/// and carried here, with whom it is for said the way the connect said
/// it. The rules:
///
/// 1. **Served as a message request is.** The civilization that holds the
///    connect checks the content against the agent's image, gives the
///    message its place in the agent's order as it reads it, admits it,
///    and answers on this channel exactly what it would answer the
///    request on a scope: its fate, or — watched — what the agent's
///    log took of it. See the
///    [response](crate::civilization::endpoints::agents::message::server::response::Frame).
/// 2. **For the connect's own agent.** `agent` is the agent the
///    connect was opened for. A request naming any other is answered
///    [`NotConnected`](crate::civilization::endpoints::agents::message::server::response::Frame::NotConnected)
///    and reaches nobody.
/// 3. **No grant is judged.** The connect held for the agent is what
///    allows the tool to ask it.
/// 4. **Its `id` is the asking civilization's**, minted for this one
///    message, and is what a [`MessageCancel`] names. A channel's
///    number is each hop's own where the connect is relayed, so it
///    names nothing end to end.
#[derive(Debug, Clone, PartialEq, Serialize, Deserialize)]
pub struct Message {
    /// The message, among everything this connect carries: rule 4.
    pub id: String,
    /// Whom it is for: rule 2.
    pub agent: AccountAgent,
    /// What is asked: its `type`, and that kind's members.
    #[serde(flatten)]
    pub message: request::Message,
    /// Whether to watch, as a message request's `watch` says.
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub watch: Option<bool>,
}

/// The tool wants no more of what a watched message answers: its own
/// request was cancelled, or its container is gone. The rules:
///
/// 1. **Of the watch, never of the message.** Nothing takes a message
///    back: it goes to the agent, or has, as though unwatched.
/// 2. **By the message's `id`.** The civilization that holds the connect
///    stops watching for that message and finishes its channel; what
///    it had already answered precedes the finish.
/// 3. **Nothing for what is over.** An `id` that names no message
///    still being answered changes nothing.
/// 4. **Not the wire's cancel.** The wire's own cancels go from a
///    client to its server — see [`cancel`](crate::wire::cancel) — and
///    this goes the other way, so it is a request of this endpoint's
///    own: it needs room as any channel request does, and is acted on
///    by whoever serves the connect's asks.
#[derive(Debug, Clone, PartialEq, Eq, Hash, Serialize, Deserialize)]
pub struct MessageCancel {
    /// The message: its `id`, as its [`Message`] carried it.
    pub id: String,
}

/// Tag for [`Frame::Message`].
const MESSAGE: u8 = 0;

/// Tag for [`Frame::MessageCancel`].
const MESSAGE_CANCEL: u8 = 1;

/// A tag, then that variant's own JSON.
impl Encode for Frame {
    /// The ordinary JSON failure. The tag cannot fail.
    type Error = serde_json::Error;

    fn encode(&self, out: &mut Writer<'_>) -> Result<(), Self::Error> {
        match self {
            Frame::Message(message) => {
                out.extend_from_slice(&[MESSAGE]);
                serde_json::to_writer(out, message)
            }
            Frame::MessageCancel(cancel) => {
                out.extend_from_slice(&[MESSAGE_CANCEL]);
                serde_json::to_writer(out, cancel)
            }
        }
    }
}

impl Decode<'_> for Frame {
    /// Three ways to fail, and only one of them is JSON.
    type Error = FrameError;

    fn decode(bytes: &[u8]) -> Result<Self, Self::Error> {
        let (tag, rest) = bytes.split_first().ok_or(FrameError::Empty)?;
        match *tag {
            MESSAGE => serde_json::from_slice(rest).map(Frame::Message).map_err(FrameError::Body),
            MESSAGE_CANCEL => serde_json::from_slice(rest).map(Frame::MessageCancel).map_err(FrameError::Body),
            tag => Err(FrameError::UnknownTag(tag)),
        }
    }
}

/// A connect's server channel request that could not be read.
#[derive(Debug)]
pub enum FrameError {
    /// No bytes at all, so not even a tag.
    Empty,
    /// A tag that is neither of this frame's two.
    UnknownTag(u8),
    /// What follows the tag did not parse.
    Body(serde_json::Error),
}

impl fmt::Display for FrameError {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        match self {
            FrameError::Empty => f.write_str("tools connect server channel request frame is empty"),
            FrameError::UnknownTag(tag) => write!(f, "unknown tools connect server channel request tag {tag}"),
            FrameError::Body(error) => write!(f, "tools connect server channel request did not parse: {error}"),
        }
    }
}

impl std::error::Error for FrameError {
    fn source(&self) -> Option<&(dyn std::error::Error + 'static)> {
        match self {
            FrameError::Body(error) => Some(error),
            FrameError::Empty | FrameError::UnknownTag(_) => None,
        }
    }
}
