//! Every tool an agent is served, deployed.

use std::sync::Arc;

use diverge_sdk::civilization::lifecycle::Cause;
use futures_util::future;
use tokio::sync::Mutex;

use super::{Mounted, short, tool};
use crate::containers::mcp::{How, Kind, Served};
use crate::containers::{StartError, ToolKey, connects, tools};
use crate::civilization::Civilization;
use crate::store;

/// What deploys a tool an agent is served, by how the agent has it.
#[derive(Debug, Clone, Copy)]
pub struct Causes {
    /// What deploys a tool the agent's record lists and its program
    /// does not declare.
    pub attached: Cause,
    /// What deploys a tool the agent's program declared, whether or
    /// not its record lists it too.
    pub declared: Cause,
}

impl Causes {
    /// An agent's start: a tool its record lists is deployed because
    /// the agent was, and one its program declares because the
    /// registration declared it.
    pub const SETUP: Causes = Causes { attached: Cause::AgentDeployed, declared: Cause::Registration };
    /// A message for an agent that was up already: whichever tool it
    /// is, it is brought back for the loop the message starts.
    pub const MESSAGE: Causes = Causes { attached: Cause::AgentActive, declared: Cause::AgentActive };
}

/// Every tool in `served` that is down, deployed: what an agent's
/// start does once its registration is over, and what a message does
/// before it is delivered to an agent that was up already. `mounted`
/// is the agent's container, which a tool that mounts the agent's
/// files is deployed against. The rules:
///
/// 1. **Every kind.** A tool the agent's program declared and one its
///    record lists — lazy or eager, of either scope, this civilization's or
///    another's. None is left for its first use.
/// 2. **Only what is down.** A tool whose run is live is left as it
///    is, and nothing of it is touched.
/// 3. **All at once, all waited for.** Every one that is down is
///    deployed at the same time, each by the start its kind has — a
///    start in a task of its own, one at a time per tool — and every
///    one is waited for before this answers.
/// 4. **The first that fails is the error**, in the order the agent
///    is served them: the name the agent is served it under — or,
///    where it has none yet, having never run for this agent, the
///    first eight characters of its template's id — and the
///    reason. Every other one that came up is left up, to its own
///    holds and its idle clock: nothing is stopped here.
/// 5. **No start of the agent's is waited for.** A tool that mounts
///    the agent's files is deployed against `mounted` directly, and
///    never by the way that starts its agent first —
///    [`use_tool`](tools::use_tool) — so this may run
///    inside the agent's own start, under its start lock, and wait
///    on nothing that waits on that lock. A tool's start waits for no
///    agent's otherwise.
/// 6. **Nothing is held by this.** The agent holds every tool it is
///    served while this runs — it is in setup, or a message is on its
///    way — as [`Holding`](crate::containers::Holding) states; that,
///    and not this, is what keeps what is deployed here up.
/// 7. **Every one is exposed.** A tool the agent is served with an
///    exposure that is not open has failed, running or not: it is the
///    error, and nothing is deployed. The tool's own run is left as
///    it is.
/// 8. **Every one that is up is named.** Once they were waited for,
///    each served tool with no prefix yet whose run is live is named
///    by it, in the order the agent is served them: rule 2 of
///    [`Served`].
pub async fn served(civilization: &Arc<Civilization>, served: &Mutex<Served>, mounted: &Mounted, causes: Causes) -> Result<(), (String, String)> {
    // Rule 2: read under the served lock, and acted on after it.
    let mut down = Vec::new();
    {
        let set = served.lock().await;
        for key in set.keys() {
            let Some(entry) = set.entry(key) else {
                continue;
            };
            let cause = match entry.declared_first() {
                How::Declared => causes.declared,
                How::Listed => causes.attached,
            };
            down.push((key, set.prefix(key).unwrap_or_else(|| short(&entry.template)), entry.kind, cause));
        }
    }
    // Rule 7: before anything is deployed.
    for (key, name, _, _) in &down {
        if let Err(why) = civilization.exposures.green(*key).await {
            return Err((name.clone(), StartError::Exposure(why).to_string()));
        }
    }
    let mut starting = Vec::new();
    for (key, name, kind, cause) in down {
        // Another civilization's tool is up for this agent only where the
        // agent's own connect to it is open and the hold asked for
        // on it is answered: that civilization's word that the tool runs.
        let up = match kind {
            Kind::Remote => connects::is_held(civilization, key, mounted.agent).await,
            _ => civilization.live.tool_run(key).await.is_some(),
        };
        if !up {
            starting.push((key, name, kind, cause));
        }
    }
    // Rule 3.
    let started = future::join_all(starting.into_iter().map(|(key, name, kind, cause)| async move { (name, one(civilization, key, kind, mounted, cause).await) })).await;
    // Rule 8, and what the notifications relay keeps in step with: a
    // served tool's run started.
    {
        let keys = served.lock().await.keys();
        let mut runs = Vec::new();
        for key in keys {
            if let Some(run) = civilization.live.tool_run(key).await {
                runs.push((key, run));
            }
        }
        let mut set = served.lock().await;
        for (key, run) in &runs {
            set.name(*key, &run.name);
        }
        set.started();
    }
    // Rule 4.
    match started.into_iter().find_map(|(name, outcome)| outcome.err().map(|error| (name, error.to_string()))) {
        Some(failed) => Err(failed),
        None => Ok(()),
    }
}

/// Rule 5 of [`served`]: one tool deployed — against the
/// agent's container where it is the agent's own and mounts the
/// agent's files, and as any other use of it deploys it otherwise.
/// Another civilization's tool is deployed by that civilization, for the hold
/// this one asks for on the agent's connect, and is up once that is
/// answered: see [`connects::held`]. One that is not held is the
/// failure a tool that cannot be deployed is.
pub async fn one(civilization: &Arc<Civilization>, key: ToolKey, kind: Kind, mounted: &Mounted, cause: Cause) -> Result<(), StartError> {
    if kind == Kind::Remote {
        return connects::held(civilization, key, mounted.agent, cause).await;
    }
    if kind == Kind::Own {
        let row = {
            let mut conn = civilization.store.acquire().await?;
            store::tools::by_id(&mut conn, key, false).await?
        };
        let Some(row) = row else {
            return Err(StartError::Gone);
        };
        if row.declared.agent_mounts() {
            return tool(civilization, &row, Some(mounted.clone()), cause).await.map(|_| ());
        }
    }
    tools::use_tool_as(civilization, key, Some(mounted.agent), cause).await.map(|_| ())
}
