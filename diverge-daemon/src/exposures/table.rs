//! What is exposed now, and what every tool's exposures came to.

use std::collections::HashMap;

use diverge_sdk::daemon::agent_log::Identity;
use diverge_sdk::daemon::expose::{Door, Exposure};
use tokio::sync::{Mutex, watch};
use tokio::task::JoinHandle;

use crate::containers::ToolKey;

/// The daemon's exposures: every `expose run` scope it holds, by the
/// provider and the path, and what each tool's entries came to at the
/// last [`sync`](super::sync). Nobody's record: what is here is gone
/// with the daemon, and made again from the records at its start.
#[derive(Debug, Default)]
pub struct Exposures {
    /// Held by a sync for its whole length: one at a time, the second
    /// reading the records the first left.
    pub(super) syncing: Mutex<()>,
    /// What is held, and what is shown.
    pub(super) state: Mutex<State>,
}

/// What [`Exposures`] keeps.
#[derive(Debug, Default)]
pub(super) struct State {
    /// Every scope held, by where it is open.
    pub held: HashMap<Slot, Held>,
    /// What each tool's entries came to, in the order of the entries:
    /// its template's, and then its own.
    pub shown: HashMap<ToolKey, Vec<Exposure>>,
    /// The next hold's number.
    pub next: u64,
}

/// Where an exposure is open: a path is one provider's, and one
/// identity's on it, which toward one provider is the daemon's own.
#[derive(Debug, Clone, PartialEq, Eq, Hash)]
pub(super) struct Slot {
    /// The provider.
    pub provider: Identity,
    /// The path.
    pub path: String,
}

/// One scope held.
#[derive(Debug)]
pub(super) struct Held {
    /// Its number, which no other hold has had: what tells this hold
    /// from a later one of the same slot.
    pub id: u64,
    /// The tool its requests go to.
    pub tool: ToolKey,
    /// The door they go through.
    pub door: Door,
    /// Its whole URL.
    pub url: String,
    /// Sent `true` to end it: the task cancels the scope and reads it
    /// to its finish.
    pub stop: watch::Sender<bool>,
    /// The task that holds the scope and serves its requests.
    pub task: JoinHandle<()>,
}

impl Exposures {
    /// What the tool's exposures came to, in the order of its entries;
    /// empty for a tool that exposes nothing.
    pub async fn shown(&self, tool: ToolKey) -> Vec<Exposure> {
        self.state.lock().await.shown.get(&tool).cloned().unwrap_or_default()
    }

    /// What every tool's exposures came to, for a list.
    pub async fn all_shown(&self) -> HashMap<ToolKey, Vec<Exposure>> {
        self.state.lock().await.shown.clone()
    }

    /// The hold numbered `id` ended by itself — its provider's
    /// connection gone, or the provider ending the scope: it is held
    /// no more, and its tool's exposure of that URL is shown closed,
    /// with `why`. A hold a sync ended is not told here: the sync
    /// writes what is shown itself. Nothing is opened in its place:
    /// the next sync asks again.
    pub(super) async fn ended(&self, id: u64, why: &str) {
        let mut state = self.state.lock().await;
        let Some(slot) = state.held.iter().find(|(_, held)| held.id == id).map(|(slot, _)| slot.clone()) else {
            return;
        };
        let Some(held) = state.held.remove(&slot) else {
            return;
        };
        if let Some(shown) = state.shown.get_mut(&held.tool) {
            for exposure in shown.iter_mut().filter(|exposure| exposure.url.as_deref() == Some(held.url.as_str())) {
                exposure.url = None;
                exposure.closed = Some(why.to_string());
            }
        }
    }
}
