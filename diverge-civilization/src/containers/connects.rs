//! An agent's connect to a tool another civilization runs.

use std::collections::HashMap;
use std::future::Future;
use std::pin::Pin;
use std::sync::Arc;
use std::time::Instant;

use chrono::Utc;
use diverge_sdk::civilization::creator::{self, Creator};
use diverge_sdk::civilization::endpoints::tools::connect::client::execute::ExecuteHandle as ConnectHandle;
use diverge_sdk::civilization::endpoints::tools::connect::client::{execute as tools_connect, request as connect_request};
use diverge_sdk::civilization::key;
use diverge_sdk::civilization::lifecycle::Cause;
use diverge_sdk::shared::containers::request::Image;
use diverge_sdk::shared::mcp::attestation::{self, AccountAgent};
use diverge_sdk::shared::mcp::prefix::fold;
use diverge_sdk::shared::relay::Relay;
use tokio::sync::{Mutex, Notify, watch};
use tokio::task::AbortHandle;

use super::eager::RETRY;
use super::fuse::Mounts;
use super::lifecycle::{self, End};
use super::start::{Starting, connect_failed, unnamed};
use super::{Ended, Inflight, Key, Site, StartError, ToolHandle, ToolKey, ToolRun, stop};
use crate::civilization::{Civilization, Kind};
use crate::civilizations;
use crate::store::tools::{self as tool_records, RemoteTool};
use crate::store::{self, AgentId, agents};

/// What an exchange for an agent is answered where the agent has no
/// connect to the tool open.
pub const NO_CONNECT: &str = "the agent has no connect open to the other civilization's tool";

/// How an agent's hold on another civilization's tool stands: what its
/// connect's [`holder`] says, and what a start waits on — see
/// [`held`].
#[derive(Debug, Clone, PartialEq, Eq)]
pub enum HoldState {
    /// Nothing wants the tool held, and no hold is open.
    Idle,
    /// A hold was asked for and is not answered yet.
    Asking,
    /// The other civilization answered: the tool runs there, and is held.
    Held,
    /// The last ask failed, or the other civilization ended the hold, in
    /// these words. It is asked again while it is wanted.
    Failed(String),
}

/// A [`HoldState`], with the number of the ask it is of: what tells a
/// failure that stood before a wait began from one that answers it.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct HoldNow {
    /// The asks made on this connect so far.
    pub attempt: u64,
    /// How the hold stands.
    pub state: HoldState,
}

/// One agent's connect to one tool another civilization runs: a `tools
/// connect` scope on that civilization, opened for this agent and for
/// nothing else, on a connection picked for it from those the
/// civilization keeps to that one. The rules:
///
/// 1. **One agent's own.** Every agent that lists the tool has its
///    own, so the tool is called by each as a caller of its own, on an
///    MCP session of its own, and what the tool asks an agent comes on
///    that agent's connect.
/// 2. **It says whose.** The connect's request names the agent as the
///    other civilization holds it — this civilization's identity, the agent's
///    template and index — which is how the tool names it back. The
///    other civilization serves it only while it holds the agent with the
///    tool attached, which this civilization keeps it doing: see
///    [`externals`](crate::externals). A connect refused as not
///    attached starts a sync, and its supervisor asks again.
/// 3. **Open for as long as the agent lists the tool.** Every connect
///    has its supervisor — see [`keep`] — which opens it again when it
///    is lost. Nothing closes one for want of use: an open connect
///    holds no lazy tool on the other civilization, and it is what the
///    tool's messages to the agent come on, whether or not the agent
///    runs.
/// 4. **The tool is held through it as a tool of this civilization's is
///    held.** `wanted` counts what wants the tool held for this agent
///    — the agent holding its tools: in setup, with a message on its
///    way, or active, as [`Holding`](super::Holding) states — and the
///    connect's [`holder`] keeps one hold open on the other civilization
///    while that count is above zero, and none while it is zero. An
///    exchange in flight on the connect holds the tool there by
///    itself, as an exchange into any tool does, and counts nothing
///    here. This civilization neither knows nor asks whether the tool is
///    lazy or eager.
/// 5. **Its end is its own.** A connect that is lost, or closed, takes
///    down nothing of another agent's. The tool is present here while
///    any agent's connect is open: see [`ConnectedTool`].
pub struct AgentConnect {
    /// The agent.
    pub agent: AgentId,
    /// The agent as the connect stated it: rule 2.
    pub named: AccountAgent,
    /// The connect scope on the other civilization: what the tool's MCP
    /// exchanges are put on.
    pub connect: ConnectHandle,
    /// Rule 4: what wants the tool held for this agent, shared with
    /// whoever counts into it — see
    /// [`Live::connect_hold`](crate::civilization::Live::connect_hold).
    pub wanted: Arc<Inflight>,
    /// Rule 4: the hold on the other civilization, as it stands.
    pub hold: watch::Sender<HoldNow>,
    /// The holder told to ask again at once: by whoever waits on a
    /// hold that failed.
    again: Notify,
    /// Its tasks, aborted at its end: the waiter, the reader of what
    /// the tool asks, each answer to that, and the holder.
    pub tasks: Mutex<Vec<AbortHandle>>,
    /// The watched messages the tool sent that are being answered, by
    /// the id each carried: told `true` when the tool wants no more of
    /// one.
    pub messages: Mutex<HashMap<String, watch::Sender<bool>>>,
    /// Whether it is over.
    over: watch::Sender<bool>,
}

impl AgentConnect {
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

    /// Everything of the connect let go, once: the other civilization told
    /// the connect is over — which ends every hold open on it there,
    /// and its scope, on a connection that goes on carrying whatever
    /// else is open on it — and every task of its ended, the holder
    /// among them. Never called from one of those tasks, since it
    /// aborts them: one of them that ends the connect hands the end to
    /// a task of its own.
    async fn finish(&self) {
        if self.over.send_replace(true) {
            return;
        }
        let _ = self.connect.disconnect().await;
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
    civilization: Arc<Civilization>,
    tool: ToolKey,
    agent: AgentId,
    held: Option<tokio::sync::OwnedMutexGuard<()>>,
}

impl Opening {
    async fn hold(civilization: &Arc<Civilization>, tool: ToolKey, agent: AgentId) -> Opening {
        let lock = civilization.live.opening(tool, agent).await;
        let held = lock.lock_owned().await;
        Opening { civilization: Arc::clone(civilization), tool, agent, held: Some(held) }
    }
}

impl Drop for Opening {
    fn drop(&mut self) {
        drop(self.held.take());
        if let Ok(runtime) = tokio::runtime::Handle::try_current() {
            let (civilization, tool, agent) = (Arc::clone(&self.civilization), self.tool, self.agent);
            runtime.spawn(async move { civilization.live.opened(tool, agent).await });
        }
    }
}

/// The agent's connect to the tool as it stands now, with the tool's
/// run: `None` where it has none open.
pub async fn open_now(civilization: &Civilization, tool: ToolKey, agent: AgentId) -> Option<(Arc<ToolRun>, Arc<AgentConnect>)> {
    let run = civilization.live.tool_run(tool).await?;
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
/// 2. **On a connection picked for it.** A connection to the other
///    civilization is picked — [`civilizations::pick`] — and its `tools connect`
///    opened on it, naming the tool by its template and stating the
///    agent, relayed along the tool's route where it has one. The
///    connection is let go once the scope is open on it.
/// 3. **Kept only while the agent lists the tool.** After the dial,
///    under the tool's start lock, the agent's hold on the tool is
///    read again under the template's lock: one that is gone — the
///    tool unlisted, the agent deleted, meanwhile — is the connect let
///    go and the open's failure. So no connect is kept for nobody.
/// 4. **Supervised from then on.** A connect that is kept is kept
///    open: its supervisor is started where it has none — [`keep`] —
///    so no connect is open that nothing will open again, or close.
/// 5. **The tool is present with its first connect**: its run is made
///    — one log, one `deployed` — where it has none, as rule 1 of
///    [`ConnectedTool`] states.
/// 6. **Then its tasks**: the waiter, which takes the connect down
///    when the other civilization ends it or the connection is lost; the
///    reader of what the tool asks the agent; and the holder.
/// 7. **The agent hears.** An agent that is running is told its
///    served set started something, which is what brings back its
///    relay of the tool's notifications.
///
/// Boxed, since an open starts the reader of what the tool asks, a
/// message it asks may start its agent, and an agent's start opens
/// its connects.
pub fn open(civilization: &Arc<Civilization>, tool: &RemoteTool, agent: AgentId, cause: Cause) -> Pin<Box<dyn Future<Output = Opened> + Send>> {
    let (civilization, tool) = (Arc::clone(civilization), tool.clone());
    Box::pin(async move {
        let opened = tokio::spawn(async move { opening(&civilization, &tool, agent, cause).await });
        opened.await.unwrap_or_else(|error| Err(StartError::Unfinished(error.to_string())))
    })
}

/// What an [`open`] answers: the tool's run and the agent's connect
/// in it, or why there is none.
pub type Opened = Result<(Arc<ToolRun>, Arc<AgentConnect>), StartError>;

/// What the other civilization told of the tool on a connect.
struct Told {
    image: Image,
    template: String,
    name: String,
}

async fn opening(civilization: &Arc<Civilization>, tool: &RemoteTool, agent: AgentId, cause: Cause) -> Opened {
    // Rule 1.
    let _opening = Opening::hold(civilization, tool.id, agent).await;
    if let Some(open) = open_now(civilization, tool.id, agent).await {
        return Ok(open);
    }
    let (named, record) = {
        let mut conn = civilization.store.acquire().await?;
        let Some(row) = agents::by_id(&mut conn, agent, false).await? else {
            return Err(StartError::Gone);
        };
        let record = store::civilizations::by_id(&mut conn, tool.remote.civilization, false).await?.ok_or(StartError::NoCivilization(tool.remote.civilization))?;
        // The agent as the other civilization holds it: this civilization's own
        // identity, and the agent's template and index here.
        let Some(own) = civilization.authenticator.own() else {
            return Err(StartError::Remote("this civilization has no identity of its own to name its agent by".to_string()));
        };
        (AccountAgent { civilization_issuer: own.issuer.clone(), civilization_subject: own.subject.clone(), template: row.template, index: row.index }, record)
    };
    // Rule 2.
    let picked = civilizations::pick(civilization, &record).await.map_err(StartError::Civilization)?;
    let request = connect_request::Frame {
        template: tool.template.clone(),
        agent: named.clone(),
        relay: (!tool.remote.route.is_empty()).then(|| Relay(tool.remote.route.clone())),
    };
    let opened = tools_connect::execute_attended(&picked, &request).await;
    drop(picked);
    let (connected, asks) = match opened {
        Ok(opened) => opened,
        Err(error) => {
            // The other civilization does not hold the agent with the tool
            // attached: it is brought in step, and the connect's
            // supervisor asks again.
            if matches!(error, tools_connect::ExecuteError::NotAttached) {
                crate::externals::soon(civilization, crate::externals::Pair { template: named.template.clone(), index: named.index, remote: tool.remote.clone() });
            }
            return Err(StartError::Remote(connect_failed(&error)));
        }
    };
    let told = Told {
        image: connected.image().clone(),
        template: connected.template().to_string(),
        name: connected.name().to_string(),
    };
    let connect = Arc::new(AgentConnect {
        agent,
        named,
        connect: connected,
        wanted: civilization.live.connect_hold(tool.id, agent).await,
        hold: watch::channel(HoldNow { attempt: 0, state: HoldState::Idle }).0,
        again: Notify::new(),
        tasks: Mutex::new(Vec::new()),
        messages: Mutex::new(HashMap::new()),
        over: watch::channel(false).0,
    });
    // Rules 3 and 5.
    let run = match kept(civilization, tool, &record.civilization, &connect, &told, cause).await {
        Ok(run) => run,
        Err(error) => {
            connect.finish().await;
            civilization.live.release_connect_hold(tool.id, agent).await;
            return Err(error);
        }
    };
    // Rule 6.
    {
        let mut tasks = connect.tasks.lock().await;
        let waiter = {
            let (civilization, run, connect) = (Arc::clone(civilization), Arc::clone(&run), Arc::clone(&connect));
            tokio::spawn(async move {
                // The other civilization ends no connect for its tool's run
                // ending: one that ends unasked was ended there, by its
                // finish — the tool detached there from the agent, that
                // agent deleted there or its lease run out, a relay
                // that lost the way — or was lost, the connection
                // going.
                let reason = match connect.connect.wait().await {
                    tools_connect::End::Finished => diverge_sdk::civilization::lifecycle::Reason::ConnectEnded,
                    tools_connect::End::Closed => Ended::Closed.reason(),
                };
                // The end is never taken in one of the connect's own
                // tasks, since it aborts every one of them.
                tokio::spawn(async move { close(&civilization, &run, &connect, End::Unexpected(reason)).await });
            })
        };
        tasks.push(waiter.abort_handle());
        tasks.push(tokio::spawn(crate::serve::agents::message::connected::attend(Arc::clone(civilization), Arc::clone(&run), Arc::clone(&connect), asks)).abort_handle());
        tasks.push(tokio::spawn(holder(Arc::clone(civilization), Arc::clone(&connect))).abort_handle());
    }
    // Rule 4.
    keep(civilization, tool.id, agent, cause).await;
    // Rule 7.
    if let Some(agent_run) = civilization.live.agent_run(agent).await {
        agent_run.served.lock().await.started();
    }
    civilization.live.changed(Kind::Tools);
    Ok((run, connect))
}

/// Rules 3 and 5 of [`open`]: the connect kept in the tool's run, the
/// run made where the tool has none, under the tool's start lock.
async fn kept(civilization: &Arc<Civilization>, tool: &RemoteTool, on: &diverge_sdk::shared::Identity, connect: &Arc<AgentConnect>, told: &Told, cause: Cause) -> Result<Arc<ToolRun>, StartError> {
    let _starting = Starting::hold(civilization, Key::Tool(tool.id)).await;
    // Rule 3.
    {
        let mut tx = civilization.store.begin().await?;
        tool_records::lock(&mut tx, &tool.template).await?;
        let listed = tool_records::holds::of(&mut tx, tool.id, connect.agent).await?.is_some_and(|hold| hold.listed);
        if !listed {
            return Err(StartError::Gone);
        }
        tx.commit().await.map_err(store::Error::from)?;
    }
    loop {
        // Rule 5.
        let run = match civilization.live.tool_run(tool.id).await {
            Some(run) => run,
            None => present(civilization, tool, on, told, cause).await?,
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
/// — its presence here: its log's `deployed`, naming the civilization that
/// runs it as where it is; its row's time; and its place among the
/// live runs. The tool is a sender of its own: itself, by its template
/// and the civilization it is on.
async fn present(civilization: &Arc<Civilization>, tool: &RemoteTool, on: &diverge_sdk::shared::Identity, told: &Told, cause: Cause) -> Result<Arc<ToolRun>, StartError> {
    let name = fold(&told.name).unwrap_or_default();
    // A server whose name folds to nothing names no tool: the other
    // civilization told one this civilization can serve nothing under.
    if name.is_empty() {
        return Err(StartError::Remote(unnamed(&told.name)));
    }
    let site = Site::Civilization(on.clone());
    let identity = site.identity().clone();
    let key = tool.id;
    let run = Arc::new(ToolRun {
        id: key,
        attestation: attestation::Tool {
            image: told.image.clone(),
            template: told.template.clone(),
            owner: key::Owner::Civilization(tool.remote.clone()),
        },
        sender: Creator::Tool(creator::Tool { template: tool.template.clone(), owner: key::Owner::Civilization(tool.remote.clone()) }),
        name,
        site,
        // No connection to a provider of this civilization's: the tool's
        // container is the other civilization's.
        connection: 0,
        container: None,
        handle: ToolHandle::Connected(ConnectedTool::new()),
        eager: false,
        holds: civilization.live.holds(key).await,
        // A remote tool's program is another civilization's, and opens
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
        epoch: civilization.live.epoch().await,
        log: civilization.live.tool_log(&civilization.store, key).await,
        ending: Mutex::new(None),
    });
    lifecycle::deployed(civilization.logs.clone(), run.id, Arc::clone(&run.log), run.epoch, identity, cause).await;
    // From here a failure is the run's undoing: its `deployed`.
    let recorded: Result<(), store::Error> = async {
        let mut conn = civilization.store.acquire().await?;
        tool_records::set_deployed(&mut conn, tool.id, Utc::now()).await?;
        Ok(())
    }
    .await;
    if let Err(error) = recorded {
        stop::undo_tool(civilization, run, false).await;
        return Err(error.into());
    }
    civilization.live.insert_tool(Arc::clone(&run)).await;
    civilization.live.changed(Kind::Tools);
    Ok(run)
}

/// The connect is over: everything of it let go, and it leaves its
/// tool's run — which ends, as `end` says, when this was its last
/// connect. Asked by whoever ends it: its waiter, an unlisting, a
/// listing that failed, an agent's delete. Never from one of the connect's own
/// tasks: see [`AgentConnect::finish`].
pub async fn close(civilization: &Arc<Civilization>, run: &Arc<ToolRun>, connect: &Arc<AgentConnect>, end: End) {
    connect.finish().await;
    let ToolHandle::Connected(remote) = &run.handle else {
        return;
    };
    let last = remote.forget(connect).await;
    if last {
        run.end_as(end).await;
        stop::ended_tool(civilization, Arc::clone(run)).await;
    } else {
        civilization.live.changed(Kind::Tools);
    }
}

/// One connect's holder: rule 4 of [`AgentConnect`]. It keeps one
/// hold open on the other civilization while anything wants the tool held
/// for the connect's agent, and none while nothing does. The rules:
///
/// 1. **Asked when it is wanted.** The count going above zero is the
///    ask: a [`Hold`](tools_connect::Hold) opened on the connect,
///    which the other civilization answers once the tool runs there,
///    starting it where it is down. What it answers is said on
///    `hold`: [`HoldState::Held`], or the failure.
/// 2. **Let go when it is wanted no more.** The count back at zero is
///    the hold dropped, which sends its cancel: the other civilization holds
///    the tool for this agent no more from there, and its own idle
///    clock counts. An ask still unanswered is let go of the same way.
/// 3. **Asked again while it is wanted.** A hold the other civilization
///    ended — the tool's run ended under it — is asked for again at
///    once, which starts the tool there again: what this civilization
///    does itself for a tool of its own that went down under a hold
///    — see [`revive`](super::revive). An ask that failed is tried
///    again after the pause every supervisor here takes, or at once
///    when something waits on the hold: see [`held`]. Nothing is
///    asked once nothing wants it.
/// 4. **The agent hears that the tool is up.** At each `Held` a
///    running agent's served set is told a tool started, which is what
///    brings back its relay of the tool's notifications: the other
///    civilization ends that stream with each run of the tool.
/// 5. **Over with the connect.** It is one of the connect's tasks: a
///    connect that ends ends it, which lets go of whatever hold it
///    had open, and the other civilization ends every hold of a scope that
///    ended besides. The connect opened anew has a holder of its own,
///    which finds the count as it stands.
async fn holder(civilization: Arc<Civilization>, connect: Arc<AgentConnect>) {
    let mut wanted = connect.wanted.subscribe();
    let mut attempt = 0;
    loop {
        // Rule 2.
        if *wanted.borrow_and_update() == 0 {
            connect.hold.send_replace(HoldNow { attempt, state: HoldState::Idle });
            if wanted.changed().await.is_err() {
                return;
            }
            continue;
        }
        // Rule 1.
        attempt += 1;
        connect.hold.send_replace(HoldNow { attempt, state: HoldState::Asking });
        let asked = tokio::select! {
            asked = connect.connect.hold() => asked,
            // Rule 2: the ask let go of.
            () = unwanted(&mut wanted) => continue,
        };
        let why = match asked {
            Ok(mut hold) => {
                connect.hold.send_replace(HoldNow { attempt, state: HoldState::Held });
                // Rule 4.
                if let Some(agent) = civilization.live.agent_run(connect.agent).await {
                    agent.served.lock().await.started();
                }
                tokio::select! {
                    // Rule 3: asked again at once.
                    () = hold.ended() => {
                        connect.hold.send_replace(HoldNow { attempt, state: HoldState::Failed("the other civilization holds the tool no more".to_string()) });
                        continue;
                    }
                    // Rule 2: the hold dropped here.
                    () = unwanted(&mut wanted) => continue,
                }
            }
            Err(error) => error.to_string(),
        };
        // Rule 3: an ask that failed, after the pause.
        connect.hold.send_replace(HoldNow { attempt, state: HoldState::Failed(why) });
        tokio::select! {
            () = tokio::time::sleep(RETRY) => {}
            () = connect.again.notified() => {}
            () = unwanted(&mut wanted) => {}
        }
    }
}

/// Resolves once nothing wants the hold.
async fn unwanted(wanted: &mut watch::Receiver<usize>) {
    while *wanted.borrow_and_update() > 0 {
        if wanted.changed().await.is_err() {
            return;
        }
    }
}

/// Whether the tool is held for the agent now: its connect open, and
/// the hold on it answered.
pub async fn is_held(civilization: &Civilization, tool: ToolKey, agent: AgentId) -> bool {
    match open_now(civilization, tool, agent).await {
        Some((_, connect)) => connect.hold.borrow().state == HoldState::Held,
        None => false,
    }
}

/// The tool held for the agent, waited for: what an agent's start and
/// a message's delivery do for another civilization's tool where they
/// deploy a tool of this civilization's — see
/// [`deploy::served`](super::deploy::served). The rules:
///
/// 1. **Its connect, found open or opened**, once: one that cannot be
///    opened is the failure.
/// 2. **Counted in for the wait.** The waiter wants the tool held for
///    as long as it waits, whatever else does, so it never waits on a
///    hold nobody asks for: an agent that is up and holds nothing — a
///    tool listed on it while it is idle — has its tool held for the
///    length of this, and then left to the other civilization's idle clock,
///    as a tool of this civilization's deployed for it would be.
/// 3. **`Held` is the answer.** A hold that stands answers at once.
/// 4. **A failure answers only if it is this wait's.** One that stood
///    when the wait began says nothing of now: the holder is told to
///    ask again at once, and the wait is for that ask. An ask in
///    progress when the wait began is this wait's.
/// 5. **A connect that ends meanwhile is the failure.**
pub async fn held(civilization: &Arc<Civilization>, tool: ToolKey, agent: AgentId, cause: Cause) -> Result<(), StartError> {
    // Rule 2.
    let wanted = civilization.live.connect_hold(tool, agent).await;
    let wanting = wanted.enter();
    let outcome = waited(civilization, tool, agent, cause).await;
    drop(wanting);
    drop(wanted);
    civilization.live.release_connect_hold(tool, agent).await;
    outcome
}

/// Rules 1 and 3 to 5 of [`held`].
async fn waited(civilization: &Arc<Civilization>, tool: ToolKey, agent: AgentId, cause: Cause) -> Result<(), StartError> {
    // Rule 1.
    let remote = {
        let mut conn = civilization.store.acquire().await?;
        tool_records::remote_by_id(&mut conn, tool).await?
    };
    let Some(remote) = remote else {
        return Err(StartError::Gone);
    };
    let (_, connect) = open(civilization, &remote, agent, cause).await?;
    let mut now = connect.hold.subscribe();
    // Rules 3 and 4: the last ask whose failure is not this wait's.
    let since = {
        let stood = now.borrow_and_update();
        match stood.state {
            HoldState::Held => return Ok(()),
            HoldState::Asking => stood.attempt.saturating_sub(1),
            HoldState::Failed(_) => {
                connect.again.notify_one();
                stood.attempt
            }
            HoldState::Idle => stood.attempt,
        }
    };
    loop {
        tokio::select! {
            changed = now.changed() => {
                if changed.is_err() {
                    return Err(StartError::Remote(NO_CONNECT.to_string()));
                }
            }
            // Rule 5.
            () = connect.over() => return Err(StartError::Remote("the connect to the other civilization's tool ended before the tool was held".to_string())),
        }
        let stood = now.borrow_and_update();
        match &stood.state {
            HoldState::Held => return Ok(()),
            HoldState::Failed(why) if stood.attempt > since => return Err(StartError::Remote(why.clone())),
            _ => {}
        }
    }
}

/// One agent's connect to another civilization's tool, kept open: its
/// supervisor.
pub struct Kept {
    supervisor: AbortHandle,
}

/// Keep `agent`'s connect to the tool `tool` open from now on: rule 3
/// of [`AgentConnect`]. Nothing where it is kept already. The rules:
///
/// 1. **Every agent that lists a tool of another civilization's**, whatever
///    the tool is: from the listing — whose open keeps it, rule 4 of
///    [`open`] — and from every start of the civilization: [`boot`].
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
///    agent's delete, the tool's removal, the civilization's stop.
/// 4. **A store that cannot be read ends nothing.** The supervisor
///    waits the pause and reads again: only the word that the agent
///    lists the tool no more ends it.
pub async fn keep(civilization: &Arc<Civilization>, tool: ToolKey, agent: AgentId, first: Cause) {
    let mut kept = civilization.live.kept_connects.lock().await;
    if kept.contains_key(&(tool, agent)) {
        return;
    }
    let supervisor = tokio::spawn(supervise(Arc::clone(civilization), tool, agent, first)).abort_handle();
    kept.insert((tool, agent), Kept { supervisor });
}

/// The agent's connect to the tool is kept no more: its supervisor
/// ended. The connect, if open, is whoever asked's to close: see
/// [`forsake`].
pub async fn unkeep(civilization: &Civilization, tool: ToolKey, agent: AgentId) {
    let kept = civilization.live.kept_connects.lock().await.remove(&(tool, agent));
    if let Some(kept) = kept {
        kept.supervisor.abort();
    }
}

/// Rules 2 to 4 of [`keep`]. Boxed, since an open keeps and a keep
/// opens.
fn supervise(civilization: Arc<Civilization>, tool: ToolKey, agent: AgentId, first: Cause) -> Pin<Box<dyn Future<Output = ()> + Send>> {
    Box::pin(async move {
        let mut cause = first;
        loop {
            let remote = match listed(&civilization, tool, agent).await {
                Ok(Some(remote)) => remote,
                // Rule 3: read again under the lock a keep takes.
                Ok(None) => {
                    let mut kept = civilization.live.kept_connects.lock().await;
                    match listed(&civilization, tool, agent).await {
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
            match open(&civilization, &remote, agent, cause).await {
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
///    agent that lists the tool no more. An open that kept one put
///    its supervisor back — rule 4 of [`open`] — which is ended again
///    here, under the same lock.
/// 3. **Nothing for a tool of this civilization's**, which has no connect.
pub async fn forsake(civilization: &Arc<Civilization>, tool: ToolKey, agent: AgentId) {
    // Rule 1.
    unkeep(civilization, tool, agent).await;
    // Rule 2.
    {
        let _opening = Opening::hold(civilization, tool, agent).await;
        unkeep(civilization, tool, agent).await;
        if let Some((run, connect)) = open_now(civilization, tool, agent).await {
            close(civilization, &run, &connect, End::Expected).await;
        }
    }
    civilization.live.release_connect_hold(tool, agent).await;
}

/// The tool as the agent lists it now: `None` where the agent lists
/// it no more, or the tool's row is gone.
async fn listed(civilization: &Civilization, tool: ToolKey, agent: AgentId) -> Result<Option<RemoteTool>, store::Error> {
    let mut conn = civilization.store.acquire().await?;
    if !tool_records::holds::of(&mut conn, tool, agent).await?.is_some_and(|hold| hold.listed) {
        return Ok(None);
    }
    tool_records::remote_by_id(&mut conn, tool).await
}

/// Every connect kept for the tool, kept no more: the tool's row is
/// gone, or the civilization stops.
pub async fn unkeep_tool(civilization: &Civilization, tool: ToolKey) {
    let agents: Vec<AgentId> = civilization.live.kept_connects.lock().await.keys().filter(|(kept, _)| *kept == tool).map(|(_, agent)| *agent).collect();
    for agent in agents {
        unkeep(civilization, tool, agent).await;
    }
}

/// Every connect kept, kept no more: the civilization stops.
pub async fn unkeep_all(civilization: &Civilization) {
    let kept: Vec<(ToolKey, AgentId)> = civilization.live.kept_connects.lock().await.keys().copied().collect();
    for (tool, agent) in kept {
        unkeep(civilization, tool, agent).await;
    }
}

/// At the civilization's start: every agent's connect to a tool of another
/// civilization's is kept again, as the rows say — each such tool, for each
/// agent that lists it. Only the supervisors are started here:
/// nothing is waited for.
pub async fn boot(civilization: &Arc<Civilization>) -> Result<(), store::Error> {
    let kept = {
        let mut conn = civilization.store.acquire().await?;
        let mut kept = Vec::new();
        for tool in tool_records::remote_all(&mut conn).await? {
            for hold in tool_records::holds::of_tool(&mut conn, tool.id).await? {
                if hold.listed {
                    kept.push((tool.id, hold.agent));
                }
            }
        }
        kept
    };
    for (tool, agent) in kept {
        keep(civilization, tool, agent, Cause::Restart).await;
    }
    Ok(())
}
