//! Sending the message and waiting for its fate, or stopping it.

use super::super::request;
use super::super::super::server::response;
use crate::daemon::client::{pending, stream, Pending};
use crate::wire::client::handle::Handle;

/// A message that did not go out.
pub type OpenError = stream::OpenError<serde_json::Error>;

/// Send the message and hand back what waits for its fate:
/// [`Pending::wait`] reads the one answer — see [`response::Frame`] — or
/// `None`, the finish with nothing before it, after a cancel;
/// [`Pending::cancel`] sends the cancel, and nothing says whether the
/// receiver had taken the message.
pub async fn execute(handle: &Handle, request: &request::Frame) -> Result<Pending<response::Frame>, OpenError> {
    pending::execute(handle, request).await
}
