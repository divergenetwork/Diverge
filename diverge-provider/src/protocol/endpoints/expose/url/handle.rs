//! Answering an expose url, from a scope and the exposures.

use std::sync::Arc;

use diverge_sdk::provider::endpoints::expose::url::server::response;
use diverge_sdk::shared::Identity;
use diverge_sdk::wire::server::scope_handle::ScopeHandle;

use crate::protocol::endpoints::containers::run::encoded::encoded;
use crate::protocol::exposures::Exposures;

/// Answer with the base URL of the connection's identity, and end the
/// scope.
///
/// In order:
///
/// 1. A provider that does not expose — `exposures` is `None` —
///    answers `Unsupported`.
/// 2. Any other answers `Url`, the base URL the exposures give the
///    identity, whether or not it exposes anything.
/// 3. The finish.
pub async fn handle(scope: ScopeHandle, client_identity: &Identity, exposures: Option<Arc<Exposures>>) {
    let frame = match exposures {
        None => response::Frame::Unsupported,
        Some(exposures) => response::Frame::Url(response::Url { url: exposures.base(client_identity) }),
    };
    if let Some(payload) = encoded(&frame) {
        scope.send_response(&payload).await;
    }
    scope.send_response_finish().await;
}
