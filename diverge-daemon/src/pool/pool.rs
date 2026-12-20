//! One peer's connections.

use std::collections::VecDeque;
use std::fmt;
use std::future::Future;
use std::pin::Pin;
use std::sync::Arc;
use std::time::Instant;

use diverge_sdk::wire::client::handle::Handle;
use tokio::sync::{Mutex, Notify, oneshot, watch};

use super::choose::{self, Boot, Facts, Seen, Take};
use super::{HALF_LIFE, IDLE, PAUSE, Picked, Picks, Rates, WINDOW};
use crate::config::Connections;

/// One connection handed to a pool: past its handshake, and past
/// whatever else its peer asks of a connection before it is used.
pub struct Opened<T> {
    /// The connection's handle.
    pub handle: Handle,
    /// The rest of the connection's life: its reader, run to its end.
    /// The pool drives it on a task of its own, and its end is the
    /// connection leaving the pool.
    pub reading: Pin<Box<dyn Future<Output = ()> + Send>>,
    /// What the pool's owner keeps of the connection.
    pub carries: T,
}

/// How a pool opens a connection to its peer: the dial, the handshake,
/// and whatever else makes the connection one to use. A pool with none
/// opens nothing: its connections are its peer's to make.
pub trait Opener<T>: Send + Sync + 'static {
    /// One connection, or why not, in a sentence.
    fn open(&self) -> Pin<Box<dyn Future<Output = Result<Opened<T>, String>> + Send + '_>>;
}

/// Why a request was given no connection: the peer is down, in these
/// words.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct Down(pub String);

impl fmt::Display for Down {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        f.write_str(&self.0)
    }
}

impl std::error::Error for Down {}

/// The connections the daemon keeps to one peer, by the rules of
/// [`pool`](super).
pub struct Pool<T> {
    /// The daemon's settings: the fewest, the most, and the targets.
    pub(super) settings: Connections,
    /// How a connection is opened; `None` for a peer that opens its
    /// own.
    pub(super) opener: Option<Arc<dyn Opener<T>>>,
    /// Everything that changes, under the pool's one lock. Never held
    /// across anything that waits on the network.
    pub(super) state: Mutex<State<T>>,
    /// How many connections the pool has: what its owner watches.
    pub(super) count: watch::Sender<usize>,
    /// Wakes the maintainer between its ticks.
    pub(super) stir: Notify,
}

/// What a pool keeps under its lock.
pub(super) struct State<T> {
    /// Its connections.
    pub entries: Vec<Entry<T>>,
    /// How many opens are under way.
    pub opening: usize,
    /// The next connection's number: never given twice.
    next: u64,
    /// The next pick's turn: what tells which connection was picked
    /// longest ago.
    turn: u64,
    /// When the pool's first connection, of those it has now, joined:
    /// `None` while it has none. The window is measured from it.
    first: Option<Instant>,
    /// Until when the pool opens nothing: its pause.
    paused: Option<Instant>,
    /// Why the last open failed, or a connection was lost at once:
    /// what a request is told while the pool is down.
    failure: Option<String>,
    /// Why the pool is to open nothing at all, where its owner said
    /// so.
    blocked: Option<String>,
    /// When each empty connection was taken for want of room, since
    /// the pool locked in.
    pub taken: VecDeque<Instant>,
    /// Since when the pool has had no empty connection.
    pub no_empty_since: Option<Instant>,
    /// When the rates were last sampled.
    pub sampled: Instant,
    /// Whether the pool is closed, for good.
    pub closed: bool,
}

/// One connection of a pool.
pub(super) struct Entry<T> {
    /// Its number.
    pub number: u64,
    /// Its handle.
    pub handle: Handle,
    /// What the owner keeps of it.
    pub carries: Arc<T>,
    /// The picks out for it.
    pub picks: Arc<Picks>,
    /// When it joined.
    joined: Instant,
    /// What it is carrying.
    pub rates: Rates,
    /// When it was last picked, by turn.
    turn: u64,
    /// The frames it had taken in when it was last handed a request,
    /// until it takes in another: while this stands, it is passed
    /// over.
    pub handed: Option<u64>,
    /// Since when it has been empty, as the maintainer saw it.
    pub empty_since: Option<Instant>,
    /// Whether it is retired: picked only as a last resort, and closed
    /// once it is empty.
    pub retiring: bool,
}

impl<T> Entry<T> {
    /// Whether anything is open on the connection, or was just picked
    /// for it: read off the wire's own count and the picks out, with
    /// nothing waited for.
    pub fn in_use(&self) -> bool {
        self.handle.open_scopes() > 0 || self.picks.out() > 0
    }

    /// The connection as a choice sees it now.
    fn seen(&mut self, settings: &Connections) -> Seen {
        // Passed over only until a frame comes in.
        if self.handed.is_some_and(|at| self.handle.traffic().frames_in != at) {
            self.handed = None;
        }
        Seen {
            load: self.rates.load(settings),
            in_use: self.in_use(),
            passed: self.handed.is_some(),
            retiring: self.retiring,
            turn: self.turn,
        }
    }
}

impl<T> State<T> {
    /// Whether the pool is in bootstrap at `now`: it has no
    /// connection, or its first joined less than [`WINDOW`] ago.
    pub fn bootstrap(&self, now: Instant) -> bool {
        self.first.is_none_or(|first| now.duration_since(first) < WINDOW)
    }

    /// Whether the pool may open a connection at `now`: not closed,
    /// not told to open nothing, and not in its pause.
    pub fn may_open(&self, now: Instant) -> bool {
        !self.closed && self.blocked.is_none() && self.paused.is_none_or(|until| now >= until)
    }

    /// Every connection as a choice sees it.
    fn seen(&mut self, settings: &Connections) -> Vec<Seen> {
        self.entries.iter_mut().map(|entry| entry.seen(settings)).collect()
    }

    /// The connection at `take.index`, picked: its turn taken, the
    /// frames it has taken in noted, and — an empty one taken for want
    /// of room, once locked in — counted.
    fn take(&mut self, take: Take, now: Instant) -> Picked {
        self.turn += 1;
        if take.overflow {
            self.taken.push_back(now);
        }
        let turn = self.turn;
        let entry = &mut self.entries[take.index];
        entry.turn = turn;
        entry.handed = Some(entry.handle.traffic().frames_in);
        entry.empty_since = None;
        Picked::of(entry.handle.clone(), entry.number, &entry.picks)
    }

    /// Why a request gets no connection now.
    fn down(&self) -> Down {
        Down(self.blocked.clone().or_else(|| self.failure.clone()).unwrap_or_else(|| "no connection to it is open".to_string()))
    }

    /// The pool's pause begun at `now`, for `why`.
    fn pause(&mut self, now: Instant, why: String) {
        self.paused = Some(now + PAUSE);
        self.failure = Some(why);
    }
}

impl<T: Send + Sync + 'static> Pool<T> {
    /// A pool with no connection, in bootstrap, its maintainer
    /// started: with an `opener` it opens its fewest at once and keeps
    /// to the rules from there; with none it waits to be given
    /// connections — [`join`](Self::join).
    pub fn new(settings: Connections, opener: Option<Arc<dyn Opener<T>>>) -> Arc<Pool<T>> {
        let pool = Arc::new(Pool {
            settings,
            opener,
            state: Mutex::new(State {
                entries: Vec::new(),
                opening: 0,
                next: 0,
                turn: 0,
                first: None,
                paused: None,
                failure: None,
                blocked: None,
                taken: VecDeque::new(),
                no_empty_since: None,
                sampled: Instant::now(),
                closed: false,
            }),
            count: watch::channel(0).0,
            stir: Notify::new(),
        });
        tokio::spawn(super::maintain::maintain(Arc::clone(&pool)));
        pool
    }

    /// A connection for one request: see [`Picked`]. The rules are
    /// [`regular`](choose::regular)'s once the pool has locked in, and
    /// [`bootstrap`](choose::bootstrap)'s before:
    ///
    /// 1. **Locked in, it never waits.** A connection that exists is
    ///    answered at once, and none is opened for the request.
    /// 2. **In bootstrap, the request's own connection is waited
    ///    for**: opened on a task of the pool's own, so a request
    ///    given up meanwhile leaves the connection to the pool. The
    ///    wait ends when the connection joins, when its open fails, or
    ///    when the window closes — and at either of the last two the
    ///    request shares what there is.
    /// 3. **Down is said at once**, with why: no connection, and none
    ///    that may be opened now.
    pub async fn pick(self: &Arc<Self>) -> Result<Picked, Down> {
        let (waiting, until) = {
            let mut state = self.state.lock().await;
            if state.closed {
                return Err(Down("the connections to it were closed".to_string()));
            }
            let now = Instant::now();
            let seen = state.seen(&self.settings);
            // Rule 1.
            if !state.bootstrap(now) {
                return match choose::regular(&seen) {
                    Some(take) => Ok(state.take(take, now)),
                    None => Err(state.down()),
                };
            }
            let may_open = self.opener.is_some() && state.may_open(now) && state.entries.len() + state.opening < self.most();
            match choose::bootstrap(&seen, may_open) {
                Boot::Take(index) => return Ok(state.take(Take { index, overflow: false }, now)),
                Boot::Share(take) => return Ok(state.take(take, now)),
                // Rule 3.
                Boot::Down => return Err(state.down()),
                // Rule 2.
                Boot::Open => {
                    state.opening += 1;
                    let (wanted, waiting) = oneshot::channel();
                    self.open(Some(wanted));
                    (waiting, state.first.map(|first| first + WINDOW))
                }
            }
        };
        let opened = match until {
            Some(until) => {
                tokio::select! {
                    opened = waiting => opened.ok(),
                    () = tokio::time::sleep_until(until.into()) => None,
                }
            }
            None => waiting.await.ok(),
        };
        if let Some(Ok(picked)) = opened {
            return Ok(picked);
        }
        // Rule 2: what there is, shared.
        let mut state = self.state.lock().await;
        let seen = state.seen(&self.settings);
        match choose::regular(&seen) {
            Some(take) => Ok(state.take(Take { overflow: false, ..take }, Instant::now())),
            None => Err(state.down()),
        }
    }

    /// The most connections the pool opens.
    pub(super) fn most(&self) -> usize {
        self.settings.most().get() as usize
    }

    /// One open, on a task of the pool's own, already counted in
    /// `opening` by whoever asked: the connection joins the pool, and
    /// is handed to `wanted` picked where a request waits for it. A
    /// failed open begins the pool's pause.
    pub(super) fn open(self: &Arc<Self>, wanted: Option<oneshot::Sender<Result<Picked, String>>>) {
        let pool = Arc::clone(self);
        tokio::spawn(async move {
            let opened = match &pool.opener {
                Some(opener) => opener.open().await,
                None => Err("the pool opens no connection".to_string()),
            };
            let mut state = pool.state.lock().await;
            state.opening = state.opening.saturating_sub(1);
            let outcome = match opened {
                Ok(opened) if !state.closed => {
                    let index = pool.enter(&mut state, opened);
                    let entry = &state.entries[index];
                    Ok(Picked::of(entry.handle.clone(), entry.number, &entry.picks))
                }
                Ok(opened) => {
                    opened.handle.close();
                    Err("the connections to it were closed".to_string())
                }
                Err(why) => {
                    state.pause(Instant::now(), why.clone());
                    Err(why)
                }
            };
            pool.told(&state);
            drop(state);
            // A request that gave up lets its pick go: the connection
            // is the pool's all the same.
            if let Some(wanted) = wanted {
                let _ = wanted.send(outcome);
            }
        });
    }

    /// A connection its peer opened, given to the pool: what a
    /// connection the daemon accepted joins by. Its number, or `None`
    /// where the pool is closed, and the connection with it.
    pub async fn join(self: &Arc<Self>, opened: Opened<T>) -> Option<u64> {
        let mut state = self.state.lock().await;
        if state.closed {
            opened.handle.close();
            return None;
        }
        let index = self.enter(&mut state, opened);
        let number = state.entries[index].number;
        self.told(&state);
        Some(number)
    }

    /// `opened` entered among the pool's connections, its reader
    /// driven from now on a task of the pool's own, whose end is the
    /// connection leaving. Where it is in the pool's list.
    fn enter(self: &Arc<Self>, state: &mut State<T>, opened: Opened<T>) -> usize {
        let now = Instant::now();
        state.next += 1;
        let number = state.next;
        state.first.get_or_insert(now);
        state.entries.push(Entry {
            number,
            rates: Rates::new(opened.handle.traffic()),
            handle: opened.handle,
            carries: Arc::new(opened.carries),
            picks: Arc::new(Picks::default()),
            joined: now,
            turn: 0,
            handed: None,
            empty_since: Some(now),
            retiring: false,
        });
        let (pool, reading) = (Arc::clone(self), opened.reading);
        tokio::spawn(async move {
            reading.await;
            pool.left(number).await;
        });
        state.entries.len() - 1
    }

    /// The connection numbered `number` ended: it leaves the pool.
    /// The rules:
    ///
    /// 1. **Only one still in the pool.** A connection the pool closed
    ///    itself left when it was closed, and its end changes nothing.
    /// 2. **Lost at once, the pool pauses.** A connection that ended
    ///    sooner than the pause after it joined is not opened again in
    ///    a loop: the pool opens nothing for the pause.
    /// 3. **At none, the pool is in bootstrap again**, and its window
    ///    is measured from its next first connection.
    async fn left(self: &Arc<Self>, number: u64) {
        let mut state = self.state.lock().await;
        // Rule 1.
        let Some(index) = state.entries.iter().position(|entry| entry.number == number) else {
            return;
        };
        let entry = state.entries.remove(index);
        entry.handle.close();
        let now = Instant::now();
        // Rule 2.
        if now.duration_since(entry.joined) < PAUSE {
            state.pause(now, "the connection ended as soon as it was made".to_string());
        }
        // Rule 3.
        if state.entries.is_empty() {
            state.first = None;
            state.taken.clear();
            state.no_empty_since = None;
        }
        self.told(&state);
    }

    /// The owner told how many connections there are, where that
    /// changed, and the maintainer woken.
    pub(super) fn told(&self, state: &State<T>) {
        let count = state.entries.len();
        self.count.send_if_modified(|told| std::mem::replace(told, count) != count);
        self.stir.notify_one();
    }

    /// How many connections the pool has, from now on.
    pub fn count(&self) -> watch::Receiver<usize> {
        self.count.subscribe()
    }

    /// How many connections the pool has now.
    pub fn size(&self) -> usize {
        *self.count.borrow()
    }

    /// Why the pool last failed to open a connection, or lost one at
    /// once: what its owner reports while it has none.
    pub async fn failure(&self) -> Option<String> {
        let state = self.state.lock().await;
        state.blocked.clone().or_else(|| state.failure.clone())
    }

    /// What the owner keeps of each connection, by its number.
    pub async fn carried(&self) -> Vec<(u64, Arc<T>)> {
        self.state.lock().await.entries.iter().map(|entry| (entry.number, Arc::clone(&entry.carries))).collect()
    }

    /// The pool opens nothing from now on, for `why`, until
    /// [`unblock`](Self::unblock): what a peer that is there and not
    /// to be used is held by. What is open stays open.
    pub async fn block(&self, why: String) {
        self.state.lock().await.blocked = Some(why);
    }

    /// The pool opens connections again.
    pub async fn unblock(&self) {
        let mut state = self.state.lock().await;
        state.blocked = None;
        self.stir.notify_one();
    }

    /// Every connection `gone` picks out, closed now, whatever is open
    /// on it: their numbers, for whoever has to end what rode them.
    pub async fn close_where(&self, gone: impl Fn(&T) -> bool) -> Vec<u64> {
        let mut state = self.state.lock().await;
        let (closed, kept): (Vec<_>, Vec<_>) = std::mem::take(&mut state.entries).into_iter().partition(|entry| gone(&entry.carries));
        state.entries = kept;
        if state.entries.is_empty() {
            state.first = None;
            state.taken.clear();
            state.no_empty_since = None;
        }
        self.told(&state);
        drop(state);
        closed
            .into_iter()
            .map(|entry| {
                entry.handle.close();
                entry.number
            })
            .collect()
    }

    /// Every connection `old` picks out, retired: picked from now on
    /// only where nothing else is there, and closed once it is empty.
    pub async fn retire_where(&self, old: impl Fn(&T) -> bool) {
        let mut state = self.state.lock().await;
        for entry in state.entries.iter_mut().filter(|entry| old(&entry.carries)) {
            entry.retiring = true;
        }
        self.stir.notify_one();
    }

    /// The pool closed, for good: every connection closed, whatever is
    /// open on it, nothing opened again, and its maintainer ended. A
    /// request that asks from now on is told it is down.
    pub async fn close(&self) {
        let mut state = self.state.lock().await;
        state.closed = true;
        let closed = std::mem::take(&mut state.entries);
        state.first = None;
        self.told(&state);
        drop(state);
        for entry in closed {
            entry.handle.close();
        }
    }

    /// What the maintainer does at each tick: see
    /// [`maintain`](super::maintain::maintain). Whether the pool is
    /// closed, and the maintainer done.
    pub(super) async fn tend(self: &Arc<Self>) -> bool {
        let mut closing = Vec::new();
        let opens = {
            let mut state = self.state.lock().await;
            if state.closed {
                return true;
            }
            let now = Instant::now();
            let elapsed = now.duration_since(state.sampled);
            state.sampled = now;
            for entry in &mut state.entries {
                let traffic = entry.handle.traffic();
                entry.rates.sample(traffic, elapsed);
                if entry.handed.is_some_and(|at| traffic.frames_in != at) {
                    entry.handed = None;
                }
                if entry.in_use() {
                    entry.empty_since = None;
                } else {
                    entry.empty_since.get_or_insert(now);
                }
            }
            // A retired connection is closed as soon as it is empty.
            let (retired, kept): (Vec<_>, Vec<_>) = std::mem::take(&mut state.entries).into_iter().partition(|entry| entry.retiring && entry.empty_since.is_some());
            state.entries = kept;
            closing.extend(retired);
            while state.taken.front().is_some_and(|at| now.duration_since(*at) > HALF_LIFE) {
                state.taken.pop_front();
            }
            let total = state.entries.iter().filter(|entry| !entry.retiring).count();
            let empties = state.entries.iter().filter(|entry| !entry.retiring && entry.empty_since.is_some()).count();
            if empties == 0 {
                state.no_empty_since.get_or_insert(now);
            } else {
                state.no_empty_since = None;
            }
            let plan = choose::plan(&Facts {
                total,
                empties,
                opening: state.opening,
                taken: state.taken.len(),
                no_empty_for: state.no_empty_since.map(|since| now.duration_since(since)),
                bootstrap: state.bootstrap(now),
                may_open: self.opener.is_some() && state.may_open(now),
                may_close: self.opener.is_some(),
                min: self.settings.min.get() as usize,
                most: self.most(),
            });
            // The surplus: of those empty long enough, the longest
            // empty first. Chosen and taken out in this one step, so
            // nothing picks one that is being closed.
            if plan.close > 0 {
                let mut idle: Vec<(Instant, u64)> = state
                    .entries
                    .iter()
                    .filter(|entry| !entry.retiring && !entry.in_use())
                    .filter_map(|entry| entry.empty_since.filter(|since| now.duration_since(*since) >= IDLE).map(|since| (since, entry.number)))
                    .collect();
                idle.sort();
                for (_, number) in idle.into_iter().take(plan.close) {
                    if let Some(index) = state.entries.iter().position(|entry| entry.number == number) {
                        closing.push(state.entries.remove(index));
                    }
                }
            }
            if state.entries.is_empty() {
                state.first = None;
                state.taken.clear();
            }
            state.opening += plan.open;
            let count = state.entries.len();
            self.count.send_if_modified(|told| std::mem::replace(told, count) != count);
            plan.open
        };
        for entry in closing {
            entry.handle.close();
        }
        for _ in 0..opens {
            self.open(None);
        }
        false
    }
}
