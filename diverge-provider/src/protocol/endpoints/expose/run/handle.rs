//! Holding an exposure, from a scope and the exposures.

use std::sync::Arc;

use diverge_sdk::provider::endpoints::expose::path;
use diverge_sdk::provider::endpoints::expose::run::client::{channel_request, request};
use diverge_sdk::provider::endpoints::expose::run::server::response;
use diverge_sdk::shared::Identity;
use diverge_sdk::shared::error::Error;
use diverge_sdk::wire::decode::Decode as _;
use diverge_sdk::wire::frame::client::ClientFrame;
use diverge_sdk::wire::server::scope_handle::ScopeHandle;

use crate::protocol::endpoints::containers::run::encoded::encoded;
use crate::protocol::exposures::{Connector, Exposures};
use crate::protocol::release::Release;

/// Expose the request's path under the connection's identity for the
/// scope's life, and pair the halves of every request forwarded on
/// it.
///
/// In order:
///
/// 1. A provider that does not expose — `exposures` is `None` —
///    answers `Unsupported`, then the finish.
/// 2. A path that is not [`valid`](path::valid) is
///    `{"kind":"invalid"}`, then the finish.
/// 3. The path, taken under the identity — or not, which is
///    `AlreadyExposed`, then the finish.
/// 4. Exactly one response, `Exposed`.
/// 5. For the scope's life, every channel the connector opens: its
///    half of a request, quoting an id — handed to the forward waiting
///    on that id, which sends the request's body on it from then on;
///    an id nobody waits for is finished with nothing — or the cancel,
///    which ends the scope. A channel request that does not decode is
///    finished with nothing. The connector reading no more of the
///    scope ends it as the cancel does.
/// 6. The path given back, which drops every request in flight on the
///    exposure, and the finish. The giving back is a [`Release`], so a
///    scope that panics or is aborted gives the path back at the drop.
///
/// The provider's half of each request is opened by the forward, on
/// this scope, and read there; nothing here reads it.
///
/// # The request arrives decoded
///
/// [`server::handle`](crate::protocol::handle::handle) reads every
/// request once to dispatch it, and hands the result here.
pub async fn handle(scope: ScopeHandle, request: request::Frame, client_identity: &Identity, exposures: Option<Arc<Exposures>>) {
    let scope = Arc::new(scope);
    // Step 1.
    let Some(exposures) = exposures else {
        return refuse(&scope, response::Frame::Unsupported).await;
    };
    // Step 2.
    if !path::valid(&request.path) {
        return refuse(&scope, response::Frame::Error(invalid())).await;
    }
    // Step 3.
    let connector = Connector::new(Arc::clone(&scope));
    let Some(exposure) = exposures.take(client_identity, &request.path, connector).await else {
        return refuse(&scope, response::Frame::AlreadyExposed).await;
    };
    let slot = Release::new({
        let exposures = Arc::clone(&exposures);
        let identity = client_identity.clone();
        let path = request.path.clone();
        async move { exposures.release(&identity, &path).await }
    });
    // Step 4.
    send(&scope, response::Frame::Exposed).await;
    // Step 5.
    loop {
        let bytes = tokio::select! {
            received = scope.recv_channel_request() => match received {
                Some(bytes) => bytes,
                None => break,
            },
            _ = scope.over() => break,
        };
        let Ok(ClientFrame::ChannelRequest { channel, payload, .. }) = ClientFrame::decode(&bytes) else {
            continue;
        };
        match channel_request::Frame::decode(payload) {
            Ok(channel_request::Frame::Request(request_id)) => {
                if !exposure.connector.deliver(request_id, channel).await {
                    scope.send_channel_response_finish(channel).await;
                }
            }
            Ok(channel_request::Frame::Cancel) => break,
            Err(_) => scope.send_channel_response_finish(channel).await,
        }
    }
    // Step 6.
    slot.now().await;
    scope.send_response_finish().await;
}

/// One response on the scope.
async fn send(scope: &ScopeHandle, frame: response::Frame) {
    if let Some(payload) = encoded(&frame) {
        scope.send_response(&payload).await;
    }
}

/// The refusal, then the finish.
async fn refuse(scope: &ScopeHandle, frame: response::Frame) {
    send(scope, frame).await;
    scope.send_response_finish().await;
}

/// The path is not one an exposure may have.
fn invalid() -> Error {
    Error(serde_json::json!({ "kind": "invalid" }))
}
