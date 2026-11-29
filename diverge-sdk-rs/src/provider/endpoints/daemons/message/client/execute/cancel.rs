//! Ending the message from the caller's side.

use super::super::channel_request;
use crate::wire::client::handle::Handle;
use crate::wire::encode::{Encode, Writer};

/// The caller's word that the message stops: sends the one channel
/// request of a message, its cancel, after which the scope ends with
/// its finish and [`Sending::wait`](super::Sending::wait) reads `None`.
/// Nothing says whether the receiver had taken the message.
#[derive(Debug, Clone)]
pub struct Cancel {
    /// The connection the message is on.
    handle: Handle,
    /// The message's scope.
    scope: u32,
}

impl Cancel {
    /// For the message on `scope`.
    pub(super) fn new(handle: Handle, scope: u32) -> Self {
        Cancel { handle, scope }
    }

    /// The message's scope number.
    pub fn scope(&self) -> u32 {
        self.scope
    }

    /// Send the cancel. It is answered with the finishes alone. A
    /// connection already gone takes the cancel nowhere, and the scope
    /// has ended on its own.
    pub async fn cancel(&self) {
        let mut payload = Vec::new();
        channel_request::Frame::Cancel
            .encode(&mut Writer::new(&mut payload))
            .unwrap_or_else(|never| match never {});
        let _ = self.handle.send_channel_request(self.scope, &payload).await;
    }
}
