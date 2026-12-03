//! How much the container is using, asked of the runtime.

use std::sync::Arc;

use super::super::encoded::encoded;
use super::super::run::Run;

/// `memory_usage`: exactly one answer — the count, unsupported, or
/// why there is none — and the channel's finish. See
/// [`Meter`](super::super::meter::Meter).
pub(crate) async fn memory(run: Arc<Run>, channel: u32) {
    let answer = run.meter.memory().await;
    run.respond(channel, encoded(&answer)).await;
    run.finish(channel).await;
}

/// `disk_usage`: as [`memory`], of the container's own disk.
pub(crate) async fn disk(run: Arc<Run>, channel: u32) {
    let answer = run.meter.disk().await;
    run.respond(channel, encoded(&answer)).await;
    run.finish(channel).await;
}
