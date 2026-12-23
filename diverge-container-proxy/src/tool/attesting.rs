//! A caller's session transport, every message it sends attested.

use std::future::Future;
use std::sync::Arc;

use diverge_sdk::shared::mcp::attest;
use diverge_sdk::shared::mcp::attestation::Caller;
use rmcp::RoleClient;
use rmcp::model::{GetMeta as _, JsonRpcMessage};
use rmcp::service::{RxJsonRpcMessage, TxJsonRpcMessage};
use rmcp::transport::Transport;

/// The transport of one caller's session to the tool's server, which
/// stamps that caller on everything the proxy sends on it. The rules:
///
/// 1. **Every request and every notification.** Each one the session
///    sends — `server/discover`, `initialize`, `subscriptions/listen`,
///    the four exchanges, `notifications/initialized`,
///    `notifications/cancelled`, whatever rmcp itself sends — carries
///    the caller under `diverge.network` in its `_meta`, set in place
///    of whatever was there, every other member kept. A request the
///    civilization stamped already carries the same caller still.
/// 2. **Nothing added.** The stamp goes on what is sent already: no
///    request, notification or member is sent for it.
/// 3. **An answer is not stamped.** What the proxy answers the
///    server — the result of a ping, an error — is no request of the
///    caller's, and goes as it is.
/// 4. **What comes back is untouched.**
pub struct Attesting<T> {
    inner: T,
    caller: Arc<Caller>,
}

impl<T> Attesting<T> {
    /// `inner`, every message sent on it stamped with `caller`.
    pub fn new(inner: T, caller: &Caller) -> Self {
        Attesting { inner, caller: Arc::new(caller.clone()) }
    }
}

impl<T: Transport<RoleClient>> Transport<RoleClient> for Attesting<T> {
    type Error = T::Error;

    fn send(&mut self, mut item: TxJsonRpcMessage<RoleClient>) -> impl Future<Output = Result<(), Self::Error>> + Send + 'static {
        match &mut item {
            // Rule 1.
            JsonRpcMessage::Request(request) => attest(&mut request.request.get_meta_mut().0, &*self.caller),
            JsonRpcMessage::Notification(notification) => attest(&mut notification.notification.get_meta_mut().0, &*self.caller),
            // Rule 3.
            JsonRpcMessage::Response(_) | JsonRpcMessage::Error(_) => {}
        }
        self.inner.send(item)
    }

    fn receive(&mut self) -> impl Future<Output = Option<RxJsonRpcMessage<RoleClient>>> + Send {
        self.inner.receive()
    }

    fn close(&mut self) -> impl Future<Output = Result<(), Self::Error>> + Send {
        self.inner.close()
    }
}
