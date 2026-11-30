//! Asking for the base URL.

use std::fmt;

use super::super::super::server::response;
use super::super::request;
use crate::wire::client::handle::{Handle, SendError};
use crate::wire::decode::Decode;
use crate::wire::encode::{Encode, Writer};
use crate::wire::frame;

/// Ask the provider for the base URL of this connection's identity.
///
/// The request goes out, and the scope's first frame decides: the
/// base URL, the refusal of a provider that does not expose, or a
/// finish with nothing before it. The finish that follows the answer
/// is not read: this returns as soon as it has the answer.
pub async fn execute(handle: &Handle) -> Result<String, ExecuteError> {
    let mut payload = Vec::new();
    request::Frame
        .encode(&mut Writer::new(&mut payload))
        .unwrap_or_else(|error| match error {});
    let mut scope = handle.send_request(&payload).await.map_err(ExecuteError::Send)?;
    let bytes = scope.response_receiver.recv().await.ok_or(ExecuteError::Closed)?;
    let envelope = frame::server::ServerFrame::decode(&bytes).map_err(ExecuteError::Frame)?;
    let frame::server::ServerFrame::Response { payload, .. } = envelope else {
        return Err(ExecuteError::Unanswered);
    };
    match response::Frame::decode(payload).map_err(ExecuteError::Response)? {
        response::Frame::Url(url) => Ok(url.url),
        response::Frame::Unsupported => Err(ExecuteError::Unsupported),
    }
}

/// An expose url that did not produce a base URL.
#[derive(Debug)]
pub enum ExecuteError {
    /// The request never went out.
    Send(SendError),
    /// The connection ended before an answer arrived.
    Closed,
    /// The provider finished the scope without answering.
    Unanswered,
    /// What came back was not a frame.
    Frame(frame::FrameError),
    /// The answer did not parse.
    Response(response::FrameError),
    /// The provider refused: it does not expose. The protocol's
    /// defined refusal, not a failure.
    Unsupported,
}

impl fmt::Display for ExecuteError {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        match self {
            ExecuteError::Send(error) => write!(f, "the request never went out: {error}"),
            ExecuteError::Closed => f.write_str("the connection ended before the base URL arrived"),
            ExecuteError::Unanswered => f.write_str("the scope finished without the base URL"),
            ExecuteError::Frame(error) => write!(f, "expose url answer did not decode: {error}"),
            ExecuteError::Response(error) => write!(f, "expose url answer did not parse: {error}"),
            ExecuteError::Unsupported => f.write_str("the provider does not expose"),
        }
    }
}

impl std::error::Error for ExecuteError {
    fn source(&self) -> Option<&(dyn std::error::Error + 'static)> {
        match self {
            ExecuteError::Send(error) => Some(error),
            ExecuteError::Frame(error) => Some(error),
            ExecuteError::Response(error) => Some(error),
            ExecuteError::Closed | ExecuteError::Unanswered | ExecuteError::Unsupported => None,
        }
    }
}
