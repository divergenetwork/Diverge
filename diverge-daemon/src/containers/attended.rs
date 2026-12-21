//! The connects open on a tool that are held for other daemons' agents.

use std::collections::HashMap;
use std::sync::{Arc, Weak};

use diverge_sdk::daemon::endpoints::agents::message::client::request::Account;
use diverge_sdk::shared::Identity;
use diverge_sdk::shared::mcp::attestation::ConnectedAgent;
use diverge_sdk::wire::server::scope_handle::ScopeHandle;
use tokio::sync::Mutex;

/// The connect scopes open on one tool that stated the agent they
/// are held for, by the account that opened each — its identity and
/// its `via`, so the agents of two clients behind one relaying account
/// are two — and that agent:
/// what a message the tool sends an account's agent is put on — see
/// [`forward`](crate::serve::agents::message::forward). One per
/// tool, in its [`Holds`](super::Holds): a scope outlives the tool's
/// runs, so whichever run sends finds it. The rules:
///
/// 1. **Only a connect that stated an agent is here.** One that stated
///    none — a client using the tool by hand — is asked nothing, and
///    is found by nothing.
/// 2. **The newest takes it.** A connect that states an account's
///    agent another open connect already stated takes its place: a
///    daemon that opens the agent's connect anew is asked on the new
///    one, whether or not the old one has ended yet.
/// 3. **A scope takes out only itself.** A connect that ends removes
///    the entry only while the entry is still its own — told by the
///    scope's id — so the end of one a newer one replaced removes
///    nothing.
/// 4. **Held weakly.** The scope is its handler's, and is finished by
///    it: nothing here keeps a scope that its handler let go.
#[derive(Debug, Default)]
pub struct Attended {
    held: Mutex<HashMap<Key, Attending>>,
}

/// What a connect is held for: the account's identity, its `via` —
/// absent and empty alike — and the agent.
type Key = (Identity, Vec<Identity>, ConnectedAgent);

/// The key of `account`'s `agent`.
fn key(account: &Account, agent: &ConnectedAgent) -> Key {
    (account.identity.clone(), account.chain().to_vec(), agent.clone())
}

/// One connect held for an agent.
#[derive(Debug)]
struct Attending {
    /// The scope's id, as its caller's attestation carries it: rule 3.
    id: String,
    /// The scope: rule 4.
    scope: Weak<ScopeHandle>,
}

impl Attended {
    /// No connect held for anyone.
    pub fn new() -> Self {
        Attended::default()
    }

    /// The connect `scope`, of the id `id`, is held for `account`'s
    /// `agent` from now: rule 2.
    pub async fn attend(&self, account: &Account, agent: ConnectedAgent, id: String, scope: &Arc<ScopeHandle>) {
        self.held.lock().await.insert(key(account, &agent), Attending { id, scope: Arc::downgrade(scope) });
    }

    /// The connect of the id `id` is over: rule 3.
    pub async fn leave(&self, account: &Account, agent: &ConnectedAgent, id: &str) {
        let mut held = self.held.lock().await;
        let key = key(account, agent);
        if held.get(&key).is_some_and(|attending| attending.id == id) {
            held.remove(&key);
        }
    }

    /// The connect held for `account`'s `agent` now, if one is open.
    pub async fn held_for(&self, account: &Account, agent: &ConnectedAgent) -> Option<Arc<ScopeHandle>> {
        self.held.lock().await.get(&key(account, agent)).and_then(|attending| attending.scope.upgrade())
    }
}
