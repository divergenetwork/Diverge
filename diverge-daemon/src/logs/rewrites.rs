//! The lock a log's latest entry is rewritten under.

use std::sync::Arc;

use tokio::sync::{OwnedRwLockReadGuard, OwnedRwLockWriteGuard, RwLock};

/// One log's lock over its latest entry, which counting a repeated
/// error rewrites in place: see [`append`](super::append). The rules:
///
/// 1. **A read shares it**, for the length of the read, so that no
///    line is read while it is being written over.
/// 2. **A count holds it alone**, from reading the latest entry to its
///    line written again, so that no read sees a line half written.
/// 3. **An append that adds an entry takes it not at all**: it writes
///    past everything a read could reach, as the index says it, and
///    the index entry last.
/// 4. **One per log**, kept beside the log's live lock: a clone is the
///    same lock.
#[derive(Debug, Clone, Default)]
pub struct Rewrites(Arc<RwLock<()>>);

impl Rewrites {
    /// A lock nobody holds.
    pub fn new() -> Self {
        Rewrites::default()
    }

    /// Rule 1.
    pub async fn read(&self) -> OwnedRwLockReadGuard<()> {
        Arc::clone(&self.0).read_owned().await
    }

    /// Rule 2.
    pub async fn write(&self) -> OwnedRwLockWriteGuard<()> {
        Arc::clone(&self.0).write_owned().await
    }
}
