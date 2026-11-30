//! Holding an exposure, from a scope, the exposures and the directory.

use std::sync::Arc;

use tokio::sync::watch;

use diverge_sdk::provider::endpoints::expose::path;
use diverge_sdk::provider::endpoints::expose::run::client::{channel_request, request};
use diverge_sdk::provider::endpoints::expose::run::server::response;
use diverge_sdk::shared::Identity;
use diverge_sdk::shared::error::Error;
use diverge_sdk::wire::decode::Decode as _;
use diverge_sdk::wire::frame::client::ClientFrame;
use diverge_sdk::wire::server::scope_handle::ScopeHandle;

use crate::protocol::directory::Directory;
use crate::protocol::endpoints::containers::run::encoded::encoded;
use crate::protocol::exposures::{Connector, Exposures, Target};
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
/// 3. A container named: one the caller is not running, or an id
///    under which nothing runs, is `{"kind":"missing"}`, alike; one
///    the caller runs that is an agent's is `{"kind":"invalid"}`; then
///    the finish.
/// 4. The path, taken under the identity — or not, which is
///    `AlreadyExposed`, then the finish.
/// 5. Exactly one response, `Exposed`.
/// 6. For the scope's life, every channel the connector opens: its
///    half of a request, quoting an id — handed to the forward waiting
///    on that id, which sends the request's body on it from then on;
///    an id nobody waits for, and any half on an exposure of a
///    container, is finished with nothing — or the cancel, which ends
///    the scope. A channel request that does not decode is finished
///    with nothing. The connector reading no more of the scope ends it
///    as the cancel does, and so does the end of the container's run,
///    where a container was named.
/// 7. The path given back, which drops every request in flight on the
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
pub async fn handle(scope: ScopeHandle, request: request::Frame, client_identity: &Identity, exposures: Option<Arc<Exposures>>, directory: Arc<Directory>) {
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
    let (target, mut run) = match &request.container {
        None => (Target::Connector(Connector::new(Arc::clone(&scope))), None),
        Some(container) => {
            if !directory.runs(&container.id, client_identity).await {
                return refuse(&scope, response::Frame::Error(missing())).await;
            }
            let Some(attached) = directory.lookup(&container.id).await else {
                return refuse(&scope, response::Frame::Error(missing())).await;
            };
            if !attached.tool {
                return refuse(&scope, response::Frame::Error(invalid())).await;
            }
            (Target::Container { proxy: attached.proxy, door: container.door }, Some(attached.ended))
        }
    };
    // Step 4.
    let Some(exposure) = exposures.take(client_identity, &request.path, target).await else {
        return refuse(&scope, response::Frame::AlreadyExposed).await;
    };
    let slot = Release::new({
        let exposures = Arc::clone(&exposures);
        let identity = client_identity.clone();
        let path = request.path.clone();
        async move { exposures.release(&identity, &path).await }
    });
    // Step 5.
    send(&scope, response::Frame::Exposed).await;
    // Step 6.
    loop {
        let bytes = tokio::select! {
            received = scope.recv_channel_request() => match received {
                Some(bytes) => bytes,
                None => break,
            },
            _ = scope.over() => break,
            () = over(&mut run) => break,
        };
        let Ok(ClientFrame::ChannelRequest { channel, payload, .. }) = ClientFrame::decode(&bytes) else {
            continue;
        };
        match channel_request::Frame::decode(payload) {
            Ok(channel_request::Frame::Request(request_id)) => {
                let delivered = match &exposure.target {
                    Target::Connector(connector) => connector.deliver(request_id, channel).await,
                    Target::Container { .. } => false,
                };
                if !delivered {
                    scope.send_channel_response_finish(channel).await;
                }
            }
            Ok(channel_request::Frame::Cancel) => break,
            Err(_) => scope.send_channel_response_finish(channel).await,
        }
    }
    // Step 7.
    slot.now().await;
    scope.send_response_finish().await;
}

/// Resolves once the container's run is over, where the exposure is of
/// a container; never, where it is not. A sender gone is the run over
/// too.
async fn over(run: &mut Option<watch::Receiver<bool>>) {
    match run {
        Some(ended) => {
            let _ = ended.wait_for(|ended| *ended).await;
        }
        None => std::future::pending().await,
    }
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

/// The path is not one an exposure may have, or the container is an
/// agent's.
fn invalid() -> Error {
    Error(serde_json::json!({ "kind": "invalid" }))
}

/// The caller runs no container under that id.
fn missing() -> Error {
    Error(serde_json::json!({ "kind": "missing" }))
}
