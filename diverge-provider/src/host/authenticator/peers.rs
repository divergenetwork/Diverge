//! The one-connection-per-identity rule.

use std::collections::HashMap;
use std::sync::atomic::{AtomicU64, Ordering};

use diverge_sdk::shared::Identity;
use tokio::sync::{Mutex, watch};

/// The identities a connection is held under now: at most one
/// connection per identity at a time, whichever end dialled. The
/// handshake takes its peer's identity as it verifies it, and a
/// connection already holding the identity is told it is replaced, so
/// that it ends: a peer whose connection vanished without a close is
/// served again on its next handshake, and not once the vanished one
/// times out. The connection lets the identity go when it ends, unless
/// a newer one holds it by then.
#[derive(Debug, Default)]
pub struct Peers {
    held: Mutex<HashMap<Identity, Held>>,
    next: AtomicU64,
}

/// The connection holding an identity: which one, and what tells it it
/// is replaced.
#[derive(Debug)]
struct Held {
    id: u64,
    replaced: watch::Sender<bool>,
}

/// One connection's hold on its peer's identity: what it gives back,
/// and what turns `true` once a newer connection holds the identity.
#[derive(Debug, Clone)]
pub struct Holding {
    identity: Identity,
    id: u64,
    replaced: watch::Receiver<bool>,
}

impl Holding {
    /// Resolves once a newer connection holds the identity.
    pub async fn replaced(&self) {
        let mut replaced = self.replaced.clone();
        let _ = replaced.wait_for(|replaced| *replaced).await;
    }
}

impl Peers {
    /// Take `identity` for a connection, telling the one holding it, if
    /// any, that it is replaced.
    pub async fn take(&self, identity: &Identity) -> Holding {
        let id = self.next.fetch_add(1, Ordering::Relaxed);
        let (replaced, receiver) = watch::channel(false);
        if let Some(previous) = self.held.lock().await.insert(identity.clone(), Held { id, replaced }) {
            previous.replaced.send_replace(true);
        }
        Holding { identity: identity.clone(), id, replaced: receiver }
    }

    /// Let `holding`'s identity go, its connection ended: only where it
    /// still holds it, and not where a newer connection does.
    pub async fn release(&self, holding: &Holding) {
        let mut held = self.held.lock().await;
        if held.get(&holding.identity).is_some_and(|held| held.id == holding.id) {
            held.remove(&holding.identity);
        }
    }
}

#[cfg(test)]
mod tests {
    use std::time::Duration;

    use super::*;

    fn daemon() -> Identity {
        Identity { issuer: "https://identity.diverge.network".into(), subject: "ronald.daemon".into() }
    }

    #[tokio::test]
    async fn a_newer_connection_replaces_the_one_holding_the_identity() {
        let peers = Peers::default();
        let old = peers.take(&daemon()).await;
        let new = peers.take(&daemon()).await;
        tokio::time::timeout(Duration::from_secs(1), old.replaced()).await.expect("the old connection is told it is replaced");
        assert!(!*new.replaced.borrow(), "the new one is not");
        // The old connection ending lets nothing go: the new one holds it.
        peers.release(&old).await;
        assert_eq!(peers.held.lock().await.get(&daemon()).map(|held| held.id), Some(new.id));
        peers.release(&new).await;
        assert!(peers.held.lock().await.is_empty());
    }

    #[tokio::test]
    async fn another_identity_is_untouched() {
        let peers = Peers::default();
        let one = peers.take(&daemon()).await;
        let other = Identity { issuer: "https://identity.diverge.network".into(), subject: "ronald.other".into() };
        let _two = peers.take(&other).await;
        assert!(!*one.replaced.borrow());
    }
}
