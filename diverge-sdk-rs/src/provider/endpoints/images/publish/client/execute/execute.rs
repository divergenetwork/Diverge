//! Opening the scope.

use super::super::request;
use super::{ExecuteError, ExecuteStream};
use crate::wire::client::handle::Handle;
use crate::wire::encode::{Encode, Writer};

/// Ask the provider to publish the image, and read what the publish
/// says.
///
/// Reads nothing before returning: the provider's first frame is a blob
/// uploaded, or the publish's result, and all of them are the stream's.
/// The stream ends at the provider's finish, which follows the result;
/// the scope's inbox is dropped, because the provider opens no channel
/// on a publish, and a caller opens one, the publish's
/// [`Cancel`](super::super::channel_request::Frame::Cancel): the stream
/// dropped before that finish sends it by itself, and the provider
/// stops the publish where it arrives (see
/// [`cancel`](crate::wire::cancel)).
pub async fn execute(handle: &Handle, request: &request::Frame) -> Result<ExecuteStream, ExecuteError> {
    let mut payload = Vec::new();
    request.encode(&mut Writer::new(&mut payload)).map_err(ExecuteError::Request)?;
    let scope = handle.send_request(&payload).await.map_err(ExecuteError::Send)?;
    Ok(ExecuteStream::new(scope.response_receiver))
}
