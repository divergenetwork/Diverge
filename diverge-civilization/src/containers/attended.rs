//! The connects open on a tool for the agents accounts hold.

use std::collections::HashMap;
use std::sync::{Arc, Weak};

use diverge_sdk::shared::Identity;
use diverge_sdk::shared::mcp::attestation::AccountAgent;
use diverge_sdk::wire::server::scope_handle::ScopeHandle;
use tokio::sync::{Mutex, watch};

use super::Inflight;

/// The connect scopes open on one tool, each for an agent an account
/// holds — see
/// [`accounts agents`](diverge_sdk::civilization::endpoints::accounts::agents)
/// — by the account's identity and that agent: what a message the
/// tool sends an account's agent is put on — see
/// [`forward`](crate::serve::agents::message::forward) — and what a
/// detach, a delete or a lease running out ends. One per tool, in its
/// [`Holds`](super::Holds): a scope outlives the tool's runs, so
/// whichever run sends finds it. The rules:
///
/// 1. **Every connect is here,** from its `Connected` to its end:
///    every connect names an agent the account holds.
/// 2. **The newest takes a message.** Where two are open for one
///    account's agent, a message is put on the one opened last: a
///    civilization that opens the agent's connect anew is asked on the new
///    one, whether or not the old one has ended yet.
/// 3. **A scope takes out only itself**, told by the scope's id, so
///    the end of one takes out no other.
/// 4. **Each can be ended from outside.** [`end`](Attended::end) tells
///    every connect for an account's agent to end; the connect's own
///    handler ends it, as it ends at a disconnect.
/// 5. **Each counts its holds.** A hold asked for on a connect is
///    counted in that connect's entry for as long as it holds, so
///    [`holding`](Attended::holding) says whether any connect for an
///    account's agent holds the tool now.
/// 6. **Held weakly.** The scope is its handler's, and is finished by
///    it: nothing here keeps a scope that its handler let go.
/// 7. **Whether one is open.** An account's agent is connected to the
///    tool while one or more of its connects is here:
///    [`open`](Attended::open). [`attend`](Attended::attend) says
///    whether it opened the first, and [`leave`](Attended::leave)
///    whether it closed the last, so whoever keeps a list of it is
///    told only when that changes.
#[derive(Debug, Default)]
pub struct Attended {
    held: Mutex<HashMap<Key, Vec<Attending>>>,
}

/// Whom a connect is for: the account's identity and the agent.
type Key = (Identity, AccountAgent);

/// One connect for an agent.
#[derive(Debug)]
struct Attending {
    /// The scope's id, as its caller's attestation carries it: rule 3.
    id: String,
    /// The scope: rule 6.
    scope: Weak<ScopeHandle>,
    /// Told `true` to end the connect: rule 4.
    end: watch::Sender<bool>,
    /// The holds asked for on it, holding now: rule 5.
    holds: Arc<Inflight>,
}

/// What a connect keeps of its entry: the word that it is to end, and
/// where its holds are counted.
pub struct Attendance {
    /// `true` once the connect is to end: rule 4.
    pub end: watch::Receiver<bool>,
    /// Where each hold on the connect is counted while it holds: rule 5.
    pub holds: Arc<Inflight>,
    /// Whether this is the first connect open for the account's agent:
    /// rule 7.
    pub first: bool,
}

impl Attended {
    /// No connect open.
    pub fn new() -> Self {
        Attended::default()
    }

    /// The connect `scope`, of the id `id`, is for `account`'s `agent`
    /// from now: rules 1 and 2.
    pub async fn attend(&self, account: &Identity, agent: &AccountAgent, id: String, scope: &Arc<ScopeHandle>) -> Attendance {
        let (end, ended) = watch::channel(false);
        let holds = Arc::new(Inflight::new());
        let entry = Attending { id, scope: Arc::downgrade(scope), end, holds: Arc::clone(&holds) };
        let mut held = self.held.lock().await;
        let entries = held.entry((account.clone(), agent.clone())).or_default();
        let first = entries.is_empty();
        entries.push(entry);
        Attendance { end: ended, holds, first }
    }

    /// The connect of the id `id` is over: rule 3. Whether it was the
    /// last open for the account's agent: rule 7.
    pub async fn leave(&self, account: &Identity, agent: &AccountAgent, id: &str) -> bool {
        let mut held = self.held.lock().await;
        let key = (account.clone(), agent.clone());
        let Some(entries) = held.get_mut(&key) else {
            return false;
        };
        let before = entries.len();
        entries.retain(|attending| attending.id != id);
        let left = entries.len() < before;
        if entries.is_empty() {
            held.remove(&key);
            return left;
        }
        false
    }

    /// Whether one or more connects for `account`'s `agent` is open:
    /// rule 7.
    pub async fn open(&self, account: &Identity, agent: &AccountAgent) -> bool {
        self.held.lock().await.get(&(account.clone(), agent.clone())).is_some_and(|entries| !entries.is_empty())
    }

    /// The connect for `account`'s `agent` a message is put on now, if
    /// one is open: rule 2.
    pub async fn held_for(&self, account: &Identity, agent: &AccountAgent) -> Option<Arc<ScopeHandle>> {
        let held = self.held.lock().await;
        held.get(&(account.clone(), agent.clone()))?.iter().rev().find_map(|attending| attending.scope.upgrade())
    }

    /// Whether any connect for `account`'s `agent` holds the tool now:
    /// rule 5.
    pub async fn holding(&self, account: &Identity, agent: &AccountAgent) -> bool {
        let held = self.held.lock().await;
        held.get(&(account.clone(), agent.clone())).is_some_and(|entries| entries.iter().any(|attending| attending.holds.is_busy()))
    }

    /// Every connect for `account`'s `agent` told to end: rule 4.
    pub async fn end(&self, account: &Identity, agent: &AccountAgent) {
        let held = self.held.lock().await;
        if let Some(entries) = held.get(&(account.clone(), agent.clone())) {
            for attending in entries {
                attending.end.send_replace(true);
            }
        }
    }
}
