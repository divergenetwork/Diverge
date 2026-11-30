//! An expose run scope, held.

use std::fmt;

use super::super::super::server::channel_request as announced;
use super::super::channel_request;
use super::Incoming;
use crate::wire::client::handle::{Handle, SendError};
use crate::wire::decode::Decode as _;
use crate::wire::encode::{Encode, Writer};
use crate::wire::frame;

/// The scope an expose run opened, held for as long as the path is
/// exposed: every request the provider forwards, the cancel, and the
/// end.
///
/// # Dropping it cancels
///
/// It holds the scope's answer. Dropped before the scope's finish, it
/// sends the exposure's cancel by itself, as [`cancel`](Self::cancel)
/// does, and the provider ends the exposure where it arrives (see
/// [`cancel`](crate::wire::cancel)).
///
/// # The requests are read here
///
/// [`next`](Self::next) is the only reader of the channels the
/// provider opens on the scope. An exposure of a container's door has
/// none; an exposure the connector serves has one per request, and a
/// holder that stops calling [`next`](Self::next) leaves the
/// provider's requests waiting, each caller's connection with them,
/// until the scope ends.
pub struct Exposing {
    handle: Handle,
    scope: u32,
    responses: crate::wire::credit::Receiver,
    requests: crate::wire::credit::Receiver,
}

impl Exposing {
    pub(super) fn new(handle: Handle, scope: u32, responses: crate::wire::credit::Receiver, requests: crate::wire::credit::Receiver) -> Self {
        Exposing { handle, scope, responses, requests }
    }

    /// The next request the provider forwards, or `None` once the
    /// scope's request stream has ended: the scope finished, or the
    /// connection went.
    ///
    /// A channel the provider opens whose payload does not decode is
    /// finished with no response, which declines it, and the next is
    /// read.
    pub async fn next(&mut self) -> Option<Incoming> {
        while let Some(bytes) = self.requests.recv().await {
            let Ok(frame::server::ServerFrame::ChannelRequest { channel, payload, .. }) = frame::server::ServerFrame::decode(&bytes) else {
                continue;
            };
            match announced::Frame::decode(payload) {
                Ok(announced) => return Some(Incoming::new(self.handle.clone(), self.scope, channel, announced)),
                Err(_) => {
                    let _ = self.handle.send_channel_response_finish(self.scope, channel).await;
                }
            }
        }
        None
    }

    /// Cancel the exposure. The channel this opens is answered with a
    /// bare finish; what follows is the scope's own finish, on
    /// [`wait`](Self::wait).
    pub async fn cancel(&self) -> Result<(), SendError> {
        let mut payload = Vec::new();
        channel_request::Frame::Cancel
            .encode(&mut Writer::new(&mut payload))
            .unwrap_or_else(|error| match error {});
        self.handle.send_channel_request(self.scope, &payload).await.map(|_| ())
    }

    /// The exposure's end: the finish, after the cancel or at the
    /// provider's own ending — the container's run over — or the
    /// connection going first.
    pub async fn wait(&mut self) -> End {
        while let Some(bytes) = self.responses.recv().await {
            match frame::server::ServerFrame::decode(&bytes) {
                Ok(frame::server::ServerFrame::ResponseFinish { .. }) => return End::Finished,
                Ok(_) => {}
                Err(_) => return End::Closed,
            }
        }
        End::Closed
    }
}

/// How an exposure ended.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum End {
    /// The finish came: the cancel was answered, or the provider ended
    /// the exposure.
    Finished,
    /// The connection ended before the finish.
    Closed,
}

impl fmt::Debug for Exposing {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        f.debug_struct("Exposing").field("scope", &self.scope).finish_non_exhaustive()
    }
}
