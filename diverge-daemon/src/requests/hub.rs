//! Every pending request and every listener, behind one lock.

use std::collections::{HashMap, HashSet};
use std::sync::Arc;

use diverge_sdk::daemon::creator::Creator;
use diverge_sdk::daemon::endpoints::requests::RequestId;
use diverge_sdk::daemon::endpoints::requests::create::client::request::To;
use rmcp::model::ContentBlock;
use tokio::sync::{Mutex, mpsc};

use super::{Listen, Party};
use crate::judge::Standing;

/// What a listener is told, in the order it is to be sent.
#[derive(Debug, Clone)]
pub enum Told {
    /// A request made of it.
    Request { id: RequestId, request: Arc<Vec<ContentBlock>>, respondable: bool, from: Creator },
    /// A request it was sent is wanted no more.
    Withdrawn(RequestId),
}

/// What becomes of a request, as its creator is told it, in order.
#[derive(Debug, Clone)]
pub enum Became {
    /// A listener was sent it: who.
    Delivered(Creator),
    /// It was answered, and is over: the answer, and who gave it.
    Responded { response: Vec<ContentBlock>, from: Creator },
}

/// A pending request, as whoever judges a listener against it needs
/// it: what it is made of, and by whose grants.
#[derive(Debug, Clone)]
pub struct Candidate {
    /// The request.
    pub id: RequestId,
    /// Whom its creator made it of.
    pub to: Arc<To>,
    /// Its creator's grants, as they were at its create.
    pub standing: Arc<Standing>,
}

/// One pending request.
struct Pending {
    /// Its content, as every listener is sent it.
    request: Arc<Vec<ContentBlock>>,
    /// Whether it takes an answer, as its creator said: rule 7.
    respondable: bool,
    /// Whom it is made of.
    to: Arc<To>,
    /// Its creator's grants at its create.
    standing: Arc<Standing>,
    /// Every listen it has been sent on: not sent twice on one listen,
    /// and the ones its end is told. A listen is taken out when it
    /// ends: rule 6.
    delivered: HashSet<Listen>,
    /// Every party its creator has been told of: told once for each,
    /// however many listens the party is sent the request on.
    named: HashSet<Party>,
    /// The way back to its creator's scope.
    creator: mpsc::UnboundedSender<Became>,
}

/// One open listen.
struct Listener {
    /// How its party is named to a creator.
    named: Creator,
    /// The way to its scope.
    told: mpsc::UnboundedSender<Told>,
}

/// What the lock protects.
#[derive(Default)]
struct State {
    pending: HashMap<RequestId, Pending>,
    /// Every open listen: a party has as many as it opened.
    listeners: HashMap<Listen, Listener>,
    /// The number the last listen opened was given: rule 8.
    listens: u64,
}

/// Every pending request and every open listen: all the state requests
/// have. The rules:
///
/// 1. **One lock, never held across a wait.** Every method takes the
///    lock, changes maps and puts words on unbounded queues, and lets
///    it go: nothing in it awaits the store, the wire or another
///    party. So no caller is ever blocked by a slow listener or a
///    slow creator.
/// 2. **A request is pending until it is taken out, once.**
///    [`respond`](Self::respond) and [`withdraw`](Self::withdraw) each
///    take it out of the map under the lock, and whoever takes it out
///    is the one that ended it. Two answers at once are two calls,
///    one after the other: the first finds the request and takes it,
///    the second finds none.
/// 3. **Sent once on a listen.** [`deliver`](Self::deliver) puts a
///    listen in the request's `delivered` set and sends only where it
///    was not there: however many times its party is found eligible —
///    by the create, by the listen opening, by a later look — the
///    request is sent once on that listen. The creator
///    is told of a party once, the first time any listen of the
///    party's is sent the request, and never again for it, however
///    many listens the party has: the request's `named` set.
/// 4. **A listen's words are in order.** A listener's request is
///    queued by `deliver` and its withdrawal by `respond` or
///    `withdraw`, each under the lock, so a withdrawal never precedes
///    the request it withdraws.
/// 5. **Judged outside.** Whether a party is one a request is made of
///    is asked of the store, so it is not asked here: a caller takes
///    the [`Candidate`]s or the parties under the lock, judges them
///    with the lock let go, and calls `deliver` for those that pass.
///    Rule 3 is what makes that safe to do from two sides at once.
/// 6. **A listen gone keeps nothing and loses nothing.** It is
///    forgotten, and it is taken out of the `delivered` set of every
///    pending request: what it was sent stays pending, for the
///    party's other listens and for everyone else, and a party
///    that listens again is sent, on the new listen, every request
///    still pending that is made of it, since a listen that ended
///    may have ended with the program that was holding the request.
///    A listen that is gone is told no withdrawal, since a queue
///    that is gone takes no word; a request withdrawn or answered
///    then is not pending for a later listen, and is not sent.
/// 7. **A request that takes no answer is ended by its creator
///    alone.** [`respond`](Self::respond) takes no answer to it:
///    it is left in the map, its creator is told nothing, and
///    nobody is told it is withdrawn. Only
///    [`withdraw`](Self::withdraw) takes it out.
/// 8. **A party has as many listens as it opens.** Each is a
///    [`Listen`]: the party, and a number drawn here, under the
///    lock, that no other listen has while the daemon runs. Every
///    listen of a party is sent what is made of the party, each by
///    rule 3; any of them may answer, by rule 2; and an answer one
///    of them gave is a withdrawal to the party's others, as it is
///    to every other listen the request was sent on. No listen is
///    refused for another being open.
#[derive(Default)]
pub struct Requests {
    state: Mutex<State>,
}

impl Requests {
    /// Nothing pending, nobody listening.
    pub fn new() -> Self {
        Requests::default()
    }

    /// Rule 8: `party` begins a listen, named `named` to creators: the
    /// listen, which is what it is known by from here to its end, and
    /// the queue its scope is told through. Whatever other listens
    /// the party has open, this one is opened.
    pub async fn listen(&self, party: Party, named: Creator) -> (Listen, mpsc::UnboundedReceiver<Told>) {
        let mut state = self.state.lock().await;
        state.listens += 1;
        let listen = Listen { party, id: state.listens };
        let (told, receiver) = mpsc::unbounded_channel();
        state.listeners.insert(listen.clone(), Listener { named, told });
        (listen, receiver)
    }

    /// `listen` is over: rule 6.
    pub async fn unlisten(&self, listen: &Listen) {
        let mut state = self.state.lock().await;
        state.listeners.remove(listen);
        for pending in state.pending.values_mut() {
            pending.delivered.remove(listen);
        }
    }

    /// Every pending request not sent on `listen`: what a listen's
    /// party is judged against, when the listen opens and when the
    /// party's record changes.
    pub async fn candidates(&self, listen: &Listen) -> Vec<Candidate> {
        let state = self.state.lock().await;
        state
            .pending
            .iter()
            .filter(|(_, pending)| !pending.delivered.contains(listen))
            .map(|(id, pending)| Candidate {
                id: id.clone(),
                to: Arc::clone(&pending.to),
                standing: Arc::clone(&pending.standing),
            })
            .collect()
    }

    /// A request begins to be pending: the queue its creator's scope
    /// is told through, and every listen open now, for the creator
    /// to judge the parties of. The request is in the map before the
    /// listens are read, in the one critical section, so a listen
    /// that opens a moment after is one that finds it among its
    /// [`candidates`](Self::candidates).
    pub async fn create(&self, id: RequestId, request: Vec<ContentBlock>, respondable: bool, to: To, standing: Standing) -> (mpsc::UnboundedReceiver<Became>, Vec<Listen>) {
        let (creator, receiver) = mpsc::unbounded_channel();
        let mut state = self.state.lock().await;
        state.pending.insert(
            id,
            Pending {
                request: Arc::new(request),
                respondable,
                to: Arc::new(to),
                standing: Arc::new(standing),
                delivered: HashSet::new(),
                named: HashSet::new(),
                creator,
            },
        );
        (receiver, state.listeners.keys().cloned().collect())
    }

    /// Rule 3: the request `id` sent on `listen`, where the request is
    /// pending, the listen is open, and it was not sent on it
    /// before. The listener is told the request, and the creator
    /// the delivery where it was not told of the listen's party before.
    pub async fn deliver(&self, id: &RequestId, listen: &Listen) {
        let mut state = self.state.lock().await;
        let State { pending, listeners, .. } = &mut *state;
        let (Some(pending), Some(listener)) = (pending.get_mut(id), listeners.get(listen)) else {
            return;
        };
        if !pending.delivered.insert(listen.clone()) {
            return;
        }
        let _ = listener.told.send(Told::Request {
            id: id.clone(),
            request: Arc::clone(&pending.request),
            respondable: pending.respondable,
            from: pending.standing.creator.clone(),
        });
        if pending.named.insert(listen.party.clone()) {
            let _ = pending.creator.send(Became::Delivered(listener.named.clone()));
        }
    }

    /// Rule 2: the answer to the request `id` given on `listen`:
    /// whether it was taken. It is taken where the request is
    /// pending, takes an answer — rule 7 — and was sent on this
    /// listen, and taking it ends the request: the creator is told
    /// the answer and who gave it, and every OTHER listen it was sent
    /// on — the answering party's own others among them, rule 8 —
    /// is told it is withdrawn. The listen that answered is told
    /// nothing here: its `true` is that word.
    pub async fn respond(&self, id: &RequestId, listen: &Listen, response: Vec<ContentBlock>) -> bool {
        let mut state = self.state.lock().await;
        // Rule 7 beside rule 2: one that takes no answer is never taken out here.
        let sent = state.pending.get(id).is_some_and(|pending| pending.respondable && pending.delivered.contains(listen));
        let Some(named) = state.listeners.get(listen).map(|listener| listener.named.clone()) else {
            return false;
        };
        if !sent {
            return false;
        }
        let Some(pending) = state.pending.remove(id) else {
            return false;
        };
        let _ = pending.creator.send(Became::Responded { response, from: named });
        for other in pending.delivered.iter().filter(|other| *other != listen) {
            if let Some(listener) = state.listeners.get(other) {
                let _ = listener.told.send(Told::Withdrawn(id.clone()));
            }
        }
        true
    }

    /// Rule 2: the request `id` taken back by its creator, or with its
    /// creator's scope: every listen it was sent on is told it is
    /// withdrawn. One already answered, or taken back, is not there,
    /// and nothing is told.
    pub async fn withdraw(&self, id: &RequestId) {
        let mut state = self.state.lock().await;
        let Some(pending) = state.pending.remove(id) else {
            return;
        };
        for listen in &pending.delivered {
            if let Some(listener) = state.listeners.get(listen) {
                let _ = listener.told.send(Told::Withdrawn(id.clone()));
            }
        }
    }
}
