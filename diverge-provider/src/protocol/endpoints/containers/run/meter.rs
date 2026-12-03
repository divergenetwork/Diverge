//! What a run reads its container's usage through.

use std::sync::Arc;

use futures_util::future::BoxFuture;

use crate::protocol::container::Container;
use diverge_sdk::provider::endpoints::info::server::response::ContainersCapabilities;
use diverge_sdk::shared::containers::usage::response::{Frame, Usage};
use diverge_sdk::shared::error::Error;

/// A run's way to its container for the two counts the runtime
/// answers, and whether the provider holds each out.
///
/// A [`Run`](super::run::Run) is of no container type — every other
/// exchange is the proxy's, over one connection — so the container is
/// held here behind [`Measured`], which is its two counts and nothing
/// else of it. The rules:
///
/// 1. **Held out, or unsupported.** A count the provider's
///    `containers` capability says `false` of is answered
///    [`Frame::Unsupported`], and the container is not asked.
/// 2. **Asked each time.** A count held out is the container's
///    answer at that call: nothing is kept between two.
/// 3. **A failure is the answer.** A container that could not be
///    measured — gone, or its runtime refusing — is
///    [`Frame::Error`], in the runtime's words.
/// 4. **The container outlives nothing by this.** The run's stop is
///    its own [`Release`](crate::protocol::release::Release); this
///    holds the same container and stops nothing. A count asked
///    after the stop is rule 3's.
pub(crate) struct Meter {
    container: Arc<dyn Measured>,
    memory: bool,
    disk: bool,
}

impl Meter {
    /// A meter on `container`, holding out what `held_out` says.
    pub(crate) fn new<C>(container: Arc<C>, held_out: &ContainersCapabilities) -> Self
    where
        C: Container + 'static,
    {
        Meter {
            container,
            memory: held_out.memory_usage,
            disk: held_out.disk_usage,
        }
    }

    /// The memory the container is using: rules 1 to 3.
    pub(crate) async fn memory(&self) -> Frame {
        if !self.memory {
            return Frame::Unsupported;
        }
        answer(self.container.memory().await)
    }

    /// What the container has written to its own disk: rules 1 to 3.
    pub(crate) async fn disk(&self) -> Frame {
        if !self.disk {
            return Frame::Unsupported;
        }
        answer(self.container.disk().await)
    }
}

/// Rules 2 and 3.
fn answer(counted: Result<u64, Error>) -> Frame {
    match counted {
        Ok(bytes) => Frame::Usage(Usage { bytes }),
        Err(error) => Frame::Error(error),
    }
}

/// A container's two counts, of whatever type the container is.
trait Measured: Send + Sync {
    /// [`Container::memory_usage`].
    fn memory(&self) -> BoxFuture<'_, Result<u64, Error>>;
    /// [`Container::disk_usage`].
    fn disk(&self) -> BoxFuture<'_, Result<u64, Error>>;
}

impl<C: Container> Measured for C {
    fn memory(&self) -> BoxFuture<'_, Result<u64, Error>> {
        Box::pin(self.memory_usage())
    }

    fn disk(&self) -> BoxFuture<'_, Result<u64, Error>> {
        Box::pin(self.disk_usage())
    }
}
