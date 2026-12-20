//! An agent's connect to a tool another daemon runs.

use std::collections::{HashMap, HashSet};
use std::future::Future;
use std::pin::Pin;
use std::sync::Arc;
use std::time::Instant;

use chrono::Utc;
use diverge_sdk::daemon::creator::{self, Creator};
use diverge_sdk::daemon::endpoints::tools::connect::client::execute::{End as ConnectEnd, ExecuteHandle as ConnectHandle};
use diverge_sdk::daemon::endpoints::tools::connect::client::{execute as tools_connect, request as connect_request};
use diverge_sdk::daemon::key;
use diverge_sdk::daemon::lifecycle::Cause;
use diverge_sdk::shared::containers::info::Mode;
use diverge_sdk::shared::containers::request::Image;
use diverge_sdk::shared::mcp::attestation::{self, ConnectedAgent};
use diverge_sdk::shared::mcp::prefix::fold;
use diverge_sdk::shared::relay::Relay;
use tokio::sync::{Mutex, watch};
use tokio::task::AbortHandle;

use super::eager::RETRY;
use super::fuse::Mounts;
use super::lifecycle::{self, End};
use super::start::{Starting, connect_failed, unnamed};
use super::{Ended, Guard, Inflight, Key, Site, StartError, ToolHandle, ToolKey, ToolRun, stop};
use crate::daemon::{Daemon, Kind};
use crate::daemons::{self, Dialled};
use crate::store::tools::{self as tool_records, RemoteTool};
use crate::store::{self, AgentId, agents};

/// What an exchange for an agent is answered where the agent has no
/// connect to the tool open.
pub const NO_CONNECT: &str = "the agent has no connect open to the other daemon's tool";

/// One agent's connect to one tool another daemon runs: a `tools
/// connect` scope on that daemon, opened for this agent and for
/// nothing else, on a connection dialled for it. The rules:
///
/// 1. **One agent's own.** Every agent that lists the tool has its
///    own, so the tool is called by each as a caller of its own, on an
///    MCP session of its own, and what the tool asks an agent comes on
///    that agent's connect.
/// 2. **It says whose.** The connect's request states the agent, by
///    its template and index, which is how the tool names it back.
/// 3. **Held as a tool of this daemon's is.** What holds it is one
///    count, `held`: its agent holding its tools — in setup, with a
///    message on its way, or active — an exchange in flight on it, a
///    message the tool sent it being answered, and, for an eager tool,
///    its supervisor. A lazy tool's is closed the daemon's idle time
///    after the last of them left, as a lazy tool's run here is
///    stopped: see [`idle`]. An eager tool's supervisor never leaves
///    while the agent lists the tool: see [`keep`].
/// 4. **Its end is its own.** A connect that is lost, or closed, takes
///    down nothing of another agent's. The tool is present here while
///    any agent's connect is open: see [`ConnectedTool`].
pub struct AgentConnect {
    /// The agent.
    pub agent: AgentId,
    /// The agent as the connect stated it: rule 2.
    pub named: ConnectedAgent,
    /// The connect scope on the other daemon: what the tool's MCP
    /// exchanges are put on.
    pub connect: ConnectHandle,
    /// The connection the scope is on, until it is let go.
    dialled: Mutex<Option<Dialled>>,
    /// Rule 3: what holds it, shared with whoever counts into it —
    /// see [`Live::connect_hold`](crate::daemon::Live::connect_hold).
    pub held: Arc<Inflight>,
    /// When it was last used: what the idle clock counts from.
    pub touched: watch::Sender<Instant>,
    /// Its tasks, aborted at its end: the waiter, the reader of what
    /// the tool asks, each answer to that, and the idle clock.
    pub tasks: Mutex<Vec<AbortHandle>>,
    /// The watched messages the tool sent that are being answered, by
    /// the id each carried: told `true` when the tool wants no more of
    /// one.
    pub messages: Mutex<HashMap<String, watch::Sender<bool>>>,
    /// Whether it is over.
    over: watch::Sender<bool>,
}

impl AgentConnect {
    /// The connect was used.
    pub fn touch(&self) {
        self.touched.send_replace(Instant::now());
    }

    /// Whether the connect is over.
    pub fn is_over(&self) -> bool {
        *self.over.borrow()
    }

    /// Resolves once the connect is over, however it ended.
    pub async fn over(&self) {
        let mut over = self.over.subscribe();
        while !*over.borrow_and_update() {
            if over.changed().await.is_err() {
                return;
            }
        }
    }

    /// Everything of the connect let go, once: the other daemon told
    /// the connect is over, the connection let go, and every task of
    /// its ended. Never called from one of those tasks, since it
    /// aborts them: one of them that ends the connect hands the end to
    /// a task of its own.
    async fn finish(&self) {
        if self.over.send_replace(true) {
            return;
        }
        let _ = self.connect.disconnect().await;
        drop(self.dialled.lock().await.take());
        for task in self.tasks.lock().await.drain(..) {
            task.abort();
        }
        self.messages.lock().await.clear();
    }
}

/// The agents' connects of one remote tool: what its run holds in
/// place of a container. The rules:
///
/// 1. **The tool is here while a connect is.** The run is made with
///    the first agent's connect and ends with the last one's leaving.
/// 2. **One lock for the set and its end.** The connects and whether
///    the set is closed sit under one lock: a connect is kept only in
///    a set that is not closed, and the last one's leaving closes it
///    there, so an open and the last close cannot cross. An open that
///    finds the set closed waits for that run's end and makes the
///    tool present anew.
/// 3. **By agent.** One connect for each agent, found by the agent's
///    id, or by the template and index a caller's attestation names.
/// 4. **One that is over is not found.** A connect whose end has
///    begun is still in the set until it has left it: nothing is put
///    on it meanwhile, and an open made then keeps a new one in its
///    place, which the old one's leaving does not take out.
pub struct ConnectedTool {
    set: Mutex<Set>,
    /// `true` once the set is closed: the run's end.
    ended: watch::Sender<bool>,
}

struct Set {
    connects: HashMap<AgentId, Arc<AgentConnect>>,
    closed: bool,
}

impl ConnectedTool {
    /// No connect yet, and not closed.
    pub fn new() -> ConnectedTool {
        ConnectedTool { set: Mutex::new(Set { connects: HashMap::new(), closed: false }), ended: watch::channel(false).0 }
    }

    /// The agent's connect, if one is open: rule 4.
    pub async fn of(&self, agent: AgentId) -> Option<Arc<AgentConnect>> {
        self.set.lock().await.connects.get(&agent).filter(|connect| !connect.is_over()).cloned()
    }

    /// The connect of the agent `session` is, if it is an agent and
    /// its connect is open: rule 3.
    pub async fn for_caller(&self, session: &attestation::Caller) -> Option<Arc<AgentConnect>> {
        let attestation::Caller::Agent(agent) = session else {
            return None;
        };
        self.set.lock().await.connects.values().find(|connect| !connect.is_over() && connect.named.template == agent.key.template && connect.named.index == agent.key.index).cloned()
    }

    /// Whether any connect is open.
    pub async fn any(&self) -> bool {
        !self.set.lock().await.connects.is_empty()
    }

    /// Rule 2: keep `connect`, unless the set is closed. Whether it
    /// was kept.
    async fn keep(&self, connect: &Arc<AgentConnect>) -> bool {
        let mut set = self.set.lock().await;
        if set.closed {
            return false;
        }
        set.connects.insert(connect.agent, Arc::clone(connect));
        true
    }

    /// Rule 2: `connect` left. Whether it was the last, which closes
    /// the set. Nothing for a connect that is not the one kept for its
    /// agent.
    async fn forget(&self, connect: &Arc<AgentConnect>) -> bool {
        let mut set = self.set.lock().await;
        if !set.connects.get(&connect.agent).is_some_and(|kept| Arc::ptr_eq(kept, connect)) {
            return false;
        }
        set.connects.remove(&connect.agent);
        if !set.connects.is_empty() || set.closed {
            return false;
        }
        set.closed = true;
        self.ended.send_replace(true);
        true
    }

    /// Every connect closed, and the set with them: the run stopped.
    pub async fn close_all(&self) {
        let connects: Vec<Arc<AgentConnect>> = {
            let mut set = self.set.lock().await;
            set.closed = true;
            set.connects.drain().map(|(_, connect)| connect).collect()
        };
        for connect in connects {
            connect.finish().await;
        }
        self.ended.send_replace(true);
    }

    /// Resolves once the set is closed.
    pub async fn ended(&self) {
        let mut ended = self.ended.subscribe();
        while !*ended.borrow_and_update() {
            if ended.changed().await.is_err() {
                return;
            }
        }
    }
}

impl Default for ConnectedTool {
    fn default() -> Self {
        ConnectedTool::new()
    }
}

/// The open lock of one agent's connect to one tool, held for the
/// length of its open: let go however the open ends, and its entry
/// then forgotten once nobody else holds it. A drop cannot wait on the
/// live map's lock, so that is a task of its own.
struct Opening {
    daemon: Arc<Daemon>,
    tool: ToolKey,
    agent: AgentId,
    held: Option<tokio::sync::OwnedMutexGuard<()>>,
}

impl Opening {
    async fn hold(daemon: &Arc<Daemon>, tool: ToolKey, agent: AgentId) -> Opening {
        let lock = daemon.live.opening(tool, agent).await;
        let held = lock.lock_owned().await;
        Opening { daemon: Arc::clone(daemon), tool, agent, held: Some(held) }
    }
}

impl Drop for Opening {
    fn drop(&mut self) {
        drop(self.held.take());
        if let Ok(runtime) = tokio::runtime::Handle::try_current() {
            let (daemon, tool, agent) = (Arc::clone(&self.daemon), self.tool, self.agent);
            runtime.spawn(async move { daemon.live.opened(tool, agent).await });
        }
    }
}

/// The agent's connect to the tool as it stands now, with the tool's
/// run: `None` where it has none open.
pub async fn open_now(daemon: &Daemon, tool: ToolKey, agent: AgentId) -> Option<(Arc<ToolRun>, Arc<AgentConnect>)> {
    let run = daemon.live.tool_run(tool).await?;
    let ToolHandle::Connected(remote) = &run.handle else {
        return None;
    };
    let connect = remote.of(agent).await?;
    Some((run, connect))
}

/// The agent's connect to the tool, found open or opened now: the
/// one way any of them is opened. Runs in a task of its own, waited
/// for, so a caller cancelled meanwhile tears nothing. The rules:
///
/// 1. **One at a time for an agent and a tool**, under their open
///    lock, held across the dial: a second open waits, and finds the
///    first's connect.
/// 2. **Dialled for it.** The other daemon is dialled at its record's
///    address — [`daemons::dial`] — and its `tools connect` opened on
///    that connection, naming the tool by its template and stating the
///    agent, relayed along the tool's route where it has one.
/// 3. **Kept only while the agent lists the tool.** After the dial,
///    under the tool's start lock, the agent's hold on the tool is
///    read again under the template's lock: one that is gone — the
///    tool unlisted, the agent deleted, meanwhile — is the connect let
///    go and the open's failure. So no connect is kept for nobody.
/// 4. **The tool's mode is kept** on its row the first time it is
///    told, and an eager tool's connects are kept open from then on,
///    for every agent that lists it: [`keep`].
/// 5. **The tool is present with its first connect**: its run is made
///    — one log, one `deployed` — where it has none, as rule 1 of
///    [`ConnectedTool`] states.
/// 6. **Then its tasks**: the waiter, which takes the connect down
///    when the other daemon ends it or the connection is lost; the
///    reader of what the tool asks the agent; and the idle clock.
/// 7. **The agent hears.** An agent that is running is told its
///    served set started something, which is what brings back its
///    relay of the tool's notifications.
///
/// Boxed, since an open starts the reader of what the tool asks, a
/// message it asks may start its agent, and an agent's start opens
/// its connects.
pub fn open(daemon: &Arc<Daemon>, tool: &RemoteTool, agent: AgentId, cause: Cause) -> Pin<Box<dyn Future<Output = Opened> + Send>> {
    let (daemon, tool) = (Arc::clone(daemon), tool.clone());
    Box::pin(async move {
        let opened = tokio::spawn(async move { opening(&daemon, &tool, agent, cause).await });
        opened.await.unwrap_or_else(|error| Err(StartError::Unfinished(error.to_string())))
    })
}

/// What an [`open`] answers: the tool's run and the agent's connect
/// in it, or why there is none.
pub type Opened = Result<(Arc<ToolRun>, Arc<AgentConnect>), StartError>;

/// What the other daemon told of the tool on a connect.
struct Told {
    image: Image,
    template: String,
    name: String,
    mode: Mode,
}

async fn opening(daemon: &Arc<Daemon>, tool: &RemoteTool, agent: AgentId, cause: Cause) -> Opened {
    // Rule 1.
    let _opening = Opening::hold(daemon, tool.id, agent).await;
    if let Some(open) = open_now(daemon, tool.id, agent).await {
        open.1.touch();
        return Ok(open);
    }
    let (named, record) = {
        let mut conn = daemon.store.acquire().await?;
        let Some(row) = agents::by_id(&mut conn, agent, false).await? else {
            return Err(StartError::Gone);
        };
        let record = store::daemons::by_id(&mut conn, tool.remote.daemon, false).await?.ok_or(StartError::NoDaemon(tool.remote.daemon))?;
        (ConnectedAgent { template: row.template, index: row.index }, record)
    };
    // Rule 2.
    let dialled = daemons::dial(daemon, &record).await.map_err(StartError::Daemon)?;
    let request = connect_request::Frame {
        template: tool.template.clone(),
        agent: Some(named.clone()),
        relay: (!tool.remote.route.is_empty()).then(|| Relay(tool.remote.route.clone())),
    };
    let (connected, asks) = tools_connect::execute_attended(&dialled.handle, &request)
        .await
        .map_err(|error| StartError::Run(connect_failed(&error)))?;
    let told = Told {
        image: connected.image().clone(),
        template: connected.template().to_string(),
        name: connected.name().to_string(),
        mode: connected.mode(),
    };
    let connect = Arc::new(AgentConnect {
        agent,
        named,
        connect: connected,
        dialled: Mutex::new(Some(dialled)),
        held: daemon.live.connect_hold(tool.id, agent).await,
        touched: watch::channel(Instant::now()).0,
        tasks: Mutex::new(Vec::new()),
        messages: Mutex::new(HashMap::new()),
        over: watch::channel(false).0,
    });
    // Rules 3 to 5.
    let run = match kept(daemon, tool, &record.daemon, &connect, &told, cause).await {
        Ok(run) => run,
        Err(error) => {
            connect.finish().await;
            daemon.live.release_connect_hold(tool.id, agent).await;
            return Err(error);
        }
    };
    // Rule 6.
    {
        let mut tasks = connect.tasks.lock().await;
        let waiter = {
            let (daemon, run, connect) = (Arc::clone(daemon), Arc::clone(&run), Arc::clone(&connect));
            tokio::spawn(async move {
                let ended = match connect.connect.wait().await {
                    ConnectEnd::Finished => Ended::Finished,
                    ConnectEnd::Closed => Ended::Closed,
                };
                // The end is never taken in one of the connect's own
                // tasks, since it aborts every one of them.
                tokio::spawn(async move { close(&daemon, &run, &connect, End::Unexpected(ended.reason())).await });
            })
        };
        tasks.push(waiter.abort_handle());
        tasks.push(tokio::spawn(crate::serve::agents::message::connected::attend(Arc::clone(daemon), Arc::clone(&run), Arc::clone(&connect), asks)).abort_handle());
        tasks.push(tokio::spawn(idle(Arc::clone(daemon), Arc::clone(&run), Arc::clone(&connect))).abort_handle());
    }
    // Rule 4.
    if told.mode == Mode::Eager {
        let listers = {
            let mut conn = daemon.store.acquire().await?;
            tool_records::holds::of_tool(&mut conn, tool.id).await?
        };
        for hold in listers.into_iter().filter(|hold| hold.listed) {
            keep(daemon, tool.id, hold.agent, cause).await;
        }
    }
    // Rule 7.
    if let Some(agent_run) = daemon.live.agent_run(agent).await {
        agent_run.served.lock().await.started();
    }
    daemon.live.changed(Kind::Tools);
    Ok((run, connect))
}

/// Rules 3 to 5 of [`open`]: the connect kept in the tool's run, the
/// run made where the tool has none, under the tool's start lock.
async fn kept(daemon: &Arc<Daemon>, tool: &RemoteTool, on: &diverge_sdk::shared::Identity, connect: &Arc<AgentConnect>, told: &Told, cause: Cause) -> Result<Arc<ToolRun>, StartError> {
    let _starting = Starting::hold(daemon, Key::Tool(tool.id)).await;
    // Rules 3 and 4.
    {
        let mut tx = daemon.store.begin().await?;
        tool_records::lock(&mut tx, &tool.template).await?;
        let listed = tool_records::holds::of(&mut tx, tool.id, connect.agent).await?.is_some_and(|hold| hold.listed);
        if !listed {
            return Err(StartError::Gone);
        }
        if tool.mode != Some(told.mode) {
            tool_records::remote_set_mode(&mut tx, tool.id, told.mode).await?;
        }
        tx.commit().await.map_err(store::Error::from)?;
    }
    loop {
        // Rule 5.
        let run = match daemon.live.tool_run(tool.id).await {
            Some(run) => run,
            None => present(daemon, tool, on, told, cause).await?,
        };
        let ToolHandle::Connected(remote) = &run.handle else {
            return Err(StartError::Gone);
        };
        if remote.keep(connect).await {
            return Ok(run);
        }
        // Rule 2 of [`ConnectedTool`]: that run's last connect has
        // left. Its end is waited for, and the tool made present anew.
        let mut ended = run.ended.subscribe();
        while !*ended.borrow_and_update() {
            if ended.changed().await.is_err() {
                break;
            }
        }
    }
}

/// Rule 5 of [`open`]: the tool's run made, with no connect in it yet
/// — its presence here: its log's `deployed`, naming the daemon that
/// runs it as where it is; its row's time; and its place among the
/// live runs. The tool is a sender of its own: itself, by its template
/// and the daemon it is on.
async fn present(daemon: &Arc<Daemon>, tool: &RemoteTool, on: &diverge_sdk::shared::Identity, told: &Told, cause: Cause) -> Result<Arc<ToolRun>, StartError> {
    let name = fold(&told.name).unwrap_or_default();
    // A server whose name folds to nothing names no tool: the other
    // daemon told one this daemon can serve nothing under.
    if name.is_empty() {
        return Err(StartError::Run(unnamed(&told.name)));
    }
    let site = Site::Daemon(on.clone());
    let identity = site.identity().clone();
    let key = tool.id;
    let run = Arc::new(ToolRun {
        id: key,
        attestation: attestation::Tool {
            image: told.image.clone(),
            template: told.template.clone(),
            owner: key::Owner::Daemon(tool.remote.clone()),
        },
        sender: Creator::Tool(creator::Tool { template: tool.template.clone(), owner: key::Owner::Daemon(tool.remote.clone()) }),
        name,
        site,
        container: None,
        handle: ToolHandle::Connected(ConnectedTool::new()),
        eager: false,
        connections: Mutex::new(HashSet::new()),
        attended: super::Attended::new(),
        held: watch::channel(false).0,
        holds: daemon.live.holds(key).await,
        // A remote tool's program is another daemon's, and opens
        // nothing on this one.
        scopes: Arc::new(Inflight::new()),
        agent: Mutex::new(None),
        inflight: Arc::new(Inflight::new()),
        files: Arc::new(Inflight::new()),
        touched: watch::channel(Instant::now()).0,
        mounts: Arc::new(Mounts::empty()),
        volumes: Vec::new(),
        ended: watch::channel(false).0,
        tasks: Mutex::new(Vec::new()),
        edits: Mutex::new(()),
        sessions: Mutex::new(HashMap::new()),
        epoch: daemon.live.epoch().await,
        log: daemon.live.tool_log(&daemon.store, key).await,
        ending: Mutex::new(None),
    });
    lifecycle::deployed(daemon.logs.clone(), run.id, Arc::clone(&run.log), run.epoch, identity, cause).await;
    // From here a failure is the run's undoing: its `deployed`.
    let recorded: Result<(), store::Error> = async {
        let mut conn = daemon.store.acquire().await?;
        tool_records::set_deployed(&mut conn, tool.id, Utc::now()).await?;
        Ok(())
    }
    .await;
    if let Err(error) = recorded {
        stop::undo_tool(daemon, run, false).await;
        return Err(error.into());
    }
    daemon.live.insert_tool(Arc::clone(&run)).await;
    daemon.live.changed(Kind::Tools);
    Ok(run)
}

/// The connect is over: everything of it let go, and it leaves its
/// tool's run — which ends, as `end` says, when this was its last
/// connect. Asked by whoever ends it: its waiter, its idle clock, an
/// unlisting, an agent's delete. Never from one of the connect's own
/// tasks: see [`AgentConnect::finish`].
pub async fn close(daemon: &Arc<Daemon>, run: &Arc<ToolRun>, connect: &Arc<AgentConnect>, end: End) {
    connect.finish().await;
    let ToolHandle::Connected(remote) = &run.handle else {
        return;
    };
    let last = remote.forget(connect).await;
    if last {
        run.end_as(end).await;
        stop::ended_tool(daemon, Arc::clone(run)).await;
    } else {
        daemon.live.changed(Kind::Tools);
    }
}

/// One connect's idle clock: rule 3 of [`AgentConnect`]. It is closed
/// only when nothing holds it and the daemon's idle time has passed
/// since the last hold left and since its last use — the rule a lazy
/// tool's run here is stopped by, see
/// [`idle_tool`](super::idle_tool), with this agent in place of every
/// agent the tool is served to. An eager tool's is held by its
/// supervisor, so this never closes one while it is kept.
async fn idle(daemon: Arc<Daemon>, run: Arc<ToolRun>, connect: Arc<AgentConnect>) {
    let mut held = connect.held.subscribe();
    let mut touched = connect.touched.subscribe();
    // When the last hold left: the open, until one has.
    let mut released = Instant::now();
    loop {
        if *held.borrow_and_update() > 0 {
            if held.changed().await.is_err() {
                return;
            }
            released = Instant::now();
            continue;
        }
        let last = *touched.borrow_and_update();
        let deadline = last.max(released) + daemon.idle;
        tokio::select! {
            () = tokio::time::sleep_until(tokio::time::Instant::from_std(deadline)) => {
                if *held.borrow() == 0 && *touched.borrow() == last {
                    // Not in this task, which the close aborts.
                    tokio::spawn(async move { close(&daemon, &run, &connect, End::Expected).await });
                    return;
                }
            }
            changed = touched.changed() => {
                if changed.is_err() {
                    return;
                }
            }
            changed = held.changed() => {
                if changed.is_err() {
                    return;
                }
            }
        }
    }
}

/// One agent's connect to an eager tool, kept open: its supervisor,
/// and the hold that keeps the idle clock from closing it.
pub struct Kept {
    supervisor: AbortHandle,
    _hold: Guard,
}

/// Keep `agent`'s connect to the eager tool `tool` open from now on:
/// what an eager tool of this daemon's is to every agent attached to
/// it, running or not. Nothing where it is kept already. The rules:
///
/// 1. **Held, so never idle.** The supervisor's hold is one of the
///    connect's holds for as long as it is kept: its idle clock does
///    not close it.
/// 2. **Opened again when it is lost.** The supervisor opens the
///    connect, waits for its end, and opens it again; an open that
///    fails is tried again after the pause every supervisor here
///    takes, and a connect that ended sooner than that pause after
///    it opened is opened again only once the pause is out: a
///    connect that cannot stay open is not dialled in a loop.
/// 3. **For as long as the agent lists the tool.** It ends by itself
///    when the tool's row or the agent's hold on it is gone — and is
///    then kept no more, its entry taken out under the lock a
///    [`keep`] puts one in under, with the listing read there, so a
///    listing made meanwhile finds either this supervisor going on
///    or no entry — and is ended by [`unkeep`]: an unlisting, the
///    agent's delete, the tool's removal, the daemon's stop.
/// 4. **A store that cannot be read ends nothing.** The supervisor
///    waits the pause and reads again: only the word that the agent
///    lists the tool no more ends it.
pub async fn keep(daemon: &Arc<Daemon>, tool: ToolKey, agent: AgentId, first: Cause) {
    let mut kept = daemon.live.kept_connects.lock().await;
    if kept.contains_key(&(tool, agent)) {
        return;
    }
    let hold = daemon.live.connect_hold(tool, agent).await.enter();
    let supervisor = tokio::spawn(supervise(Arc::clone(daemon), tool, agent, first)).abort_handle();
    kept.insert((tool, agent), Kept { supervisor, _hold: hold });
}

/// The agent's connect to the tool is kept no more: its supervisor
/// ended and its hold let go. The connect, if open, is left to its
/// idle clock, or to whoever closes it.
pub async fn unkeep(daemon: &Daemon, tool: ToolKey, agent: AgentId) {
    let kept = daemon.live.kept_connects.lock().await.remove(&(tool, agent));
    if let Some(kept) = kept {
        kept.supervisor.abort();
        drop(kept);
        daemon.live.release_connect_hold(tool, agent).await;
    }
}

/// Rules 2 and 3 of [`keep`]. Boxed, since an open keeps and a keep
/// opens.
fn supervise(daemon: Arc<Daemon>, tool: ToolKey, agent: AgentId, first: Cause) -> Pin<Box<dyn Future<Output = ()> + Send>> {
    Box::pin(async move {
        let mut cause = first;
        loop {
            let remote = match listed(&daemon, tool, agent).await {
                Ok(Some(remote)) => remote,
                // Rule 3: read again under the lock a keep takes.
                Ok(None) => {
                    let mut kept = daemon.live.kept_connects.lock().await;
                    match listed(&daemon, tool, agent).await {
                        Ok(Some(_)) => continue,
                        Ok(None) => {
                            kept.remove(&(tool, agent));
                            return;
                        }
                        Err(_) => {
                            drop(kept);
                            tokio::time::sleep(RETRY).await;
                            continue;
                        }
                    }
                }
                // Rule 4.
                Err(_) => {
                    tokio::time::sleep(RETRY).await;
                    continue;
                }
            };
            // Rule 2.
            match open(&daemon, &remote, agent, cause).await {
                Ok((_, connect)) => {
                    cause = Cause::Restart;
                    let opened = Instant::now();
                    connect.over().await;
                    if let Some(rest) = RETRY.checked_sub(opened.elapsed()) {
                        tokio::time::sleep(rest).await;
                    }
                }
                Err(_) => tokio::time::sleep(RETRY).await,
            }
        }
    })
}

/// The agent has the tool no more — it lists it no more, its listing
/// failed, or it is deleted — or the tool is gone: its connect kept
/// no more, and closed if it is open. Asked once the listing is off
/// the record. The rules:
///
/// 1. **Kept no more first**, so no supervisor opens it again.
/// 2. **Closed under its open lock.** An open of it under way is
///    waited for: one that read the listing before it went has kept
///    a connect, which is closed here; one that reads it after keeps
///    none — rule 3 of [`open`]. So no connect is left open for an
///    agent that lists the tool no more.
/// 3. **Nothing for a tool of this daemon's**, which has no connect.
pub async fn forsake(daemon: &Arc<Daemon>, tool: ToolKey, agent: AgentId) {
    // Rule 1.
    unkeep(daemon, tool, agent).await;
    // Rule 2.
    {
        let _opening = Opening::hold(daemon, tool, agent).await;
        if let Some((run, connect)) = open_now(daemon, tool, agent).await {
            close(daemon, &run, &connect, End::Expected).await;
        }
    }
    daemon.live.release_connect_hold(tool, agent).await;
}

/// The tool as the agent lists it now: `None` where the agent lists
/// it no more, or the tool's row is gone.
async fn listed(daemon: &Daemon, tool: ToolKey, agent: AgentId) -> Result<Option<RemoteTool>, store::Error> {
    let mut conn = daemon.store.acquire().await?;
    if !tool_records::holds::of(&mut conn, tool, agent).await?.is_some_and(|hold| hold.listed) {
        return Ok(None);
    }
    tool_records::remote_by_id(&mut conn, tool).await
}

/// Every connect kept for the tool, kept no more: the tool's row is
/// gone, or the daemon stops.
pub async fn unkeep_tool(daemon: &Daemon, tool: ToolKey) {
    let agents: Vec<AgentId> = daemon.live.kept_connects.lock().await.keys().filter(|(kept, _)| *kept == tool).map(|(_, agent)| *agent).collect();
    for agent in agents {
        unkeep(daemon, tool, agent).await;
    }
}

/// Every connect kept, kept no more: the daemon stops.
pub async fn unkeep_all(daemon: &Daemon) {
    let kept: Vec<(ToolKey, AgentId)> = daemon.live.kept_connects.lock().await.keys().copied().collect();
    for (tool, agent) in kept {
        unkeep(daemon, tool, agent).await;
    }
}

/// At the daemon's start: every agent's connect to an eager tool of
/// another daemon's is kept again, as the rows say — each tool whose
/// mode on record is eager, for each agent that lists it. Only the
/// supervisors are started here: nothing is waited for.
pub async fn boot(daemon: &Arc<Daemon>) -> Result<(), store::Error> {
    let kept = {
        let mut conn = daemon.store.acquire().await?;
        let mut kept = Vec::new();
        for tool in tool_records::remote_all(&mut conn).await? {
            if tool.mode != Some(Mode::Eager) {
                continue;
            }
            for hold in tool_records::holds::of_tool(&mut conn, tool.id).await? {
                if hold.listed {
                    kept.push((tool.id, hold.agent));
                }
            }
        }
        kept
    };
    for (tool, agent) in kept {
        keep(daemon, tool, agent, Cause::Restart).await;
    }
    Ok(())
}
