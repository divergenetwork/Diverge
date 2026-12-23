//! Opening the scope and reading what the build says.

use super::super::request;
use super::super::super::server::response;
use crate::civilization::client::stream;
use crate::wire::client::handle::Handle;
use crate::wire::decode::Decode as _;

/// An images build that did not open.
pub type OpenError = stream::OpenError<serde_json::Error>;

/// The stream of a build: one [`response::Frame`] per response, ended
/// by the civilization's finish.
pub type ExecuteStream = stream::ExecuteStream<response::Frame, response::FrameError>;

/// Ask the civilization to build the image, and hand back the stream of what
/// it answers, without reading anything: zero or more lines of the
/// build's output, then the one answer that ends it — see
/// [`response::Frame`] — then the civilization's finish. The stream dropped
/// before that finish sends the build's
/// [`Cancel`](super::super::channel_request::Frame::Cancel) by itself,
/// and the civilization stops the build where it arrives (see
/// [`cancel`](crate::wire::cancel)).
pub async fn execute(handle: &Handle, request: &request::Frame) -> Result<ExecuteStream, OpenError> {
    stream::execute(handle, request, |_, payload| response::Frame::decode(payload)).await
}
