//! One file, read out of the container: a scope on the proxy, its
//! pieces relayed.

use std::sync::Arc;

use futures_util::StreamExt as _;

use super::super::family::Family;
use super::super::render;
use super::super::run::Run;
use diverge_sdk::container_proxy::outside::endpoints::filesystem::read::client::execute as read;

/// Open a `filesystem::read` scope naming the file, and put every
/// piece on the caller's channel as it comes; the proxy's error last,
/// then the finish. A proxy that finishes with nothing is relayed as
/// nothing: the finish alone, the wire's could-not-serve. The caller's
/// cancel of the channel, or its scope over, lets the proxy's read go,
/// which cancels it there: no further piece is read.
pub(crate) async fn read<F: Family>(run: Arc<Run>, channel: u32, path: Vec<String>) {
    match read::execute(&run.proxy, path).await {
        Err(error) => run.respond(channel, F::read_error(&render::proxy(error))).await,
        Ok(mut pieces) => loop {
            let item = tokio::select! {
                item = pieces.next() => item,
                () = run.scope.cancelled(channel) => break,
            };
            match item {
                Some(Ok(bytes)) => run.respond(channel, F::read_body(&bytes)).await,
                Some(Err(read::ExecuteStreamError::Refused(error))) => {
                    run.respond(channel, F::read_error(&error)).await;
                    break;
                }
                Some(Err(error)) => {
                    run.respond(channel, F::read_error(&render::proxy(error))).await;
                    break;
                }
                None => break,
            }
        },
    }
    run.finish(channel).await;
}
