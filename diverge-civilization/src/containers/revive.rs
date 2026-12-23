//! A tool that went down under a hold, started again.

use std::sync::Arc;

use diverge_sdk::civilization::lifecycle::{Cause, Reason};
use tokio::sync::watch;

use super::deploy::{self, Mounted};
use super::eager::RETRY;
use super::lifecycle::End;
use super::{ToolHandle, ToolKey, ToolRun};
use crate::civilization::Civilization;
use crate::store::tools;

/// The tool's run `run` has ended and been taken down: where it ended
/// unasked while something still holds the tool, the tool is started
/// again, and kept being started until it is up or nothing holds it —
/// what an eager tool's supervisor does for a tool an agent is
/// attached to, and an eager agent's for its agent, done for a lazy
/// tool for as long as it is held. The rules:
///
/// 1. **Only an end nobody asked for.** A run stopped as asked — gone
///    idle, its record deleted, its agent's container gone from under
///    its mounts — stays down, and so does every run at the civilization's
///    own stop.
/// 2. **Only while it is held from outside its run**: while an agent
///    the tool is served to holds its tools — in setup, with a message
///    on its way, or active — or a hold asked for over a connect scope
///    is open: the count of rules 1 and 3 of
///    [`idle_tool`](super::idle_tool). Every other hold is the run's
///    own, and ended with it. A tool nothing holds is meant to be
///    down, and is left down: the retry ends the moment the last hold
///    leaves.
/// 3. **Started at once, and again after a failure.** The tool is
///    started as soon as its run is down, its cause `restart`; a start
///    that fails is tried again after the pause every supervisor here
///    takes ([`RETRY`]), for as long as rule 2 holds.
/// 4. **Not a kept tool's.** An eager tool that is kept has its
///    supervisor, which starts it again by itself. Another civilization's
///    tool has no container here: its connects are their supervisors',
///    and the hold on it is its holder's to ask for again.
/// 5. **A tool that mounts its agent's files is started against its
///    agent's container**, and only while that container is up: with
///    it gone the tool is its agent's start's to deploy.
/// 6. **Up by any hand ends it.** A run found live — another use
///    started the tool meanwhile — is the retry over.
/// 7. **The agents hear.** Every running agent the tool is served to
///    is told a served tool started, which is what brings back its
///    relay of the tool's notifications.
pub async fn after(civilization: Arc<Civilization>, run: &ToolRun) {
    // Rule 1.
    match run.end().await {
        End::Expected | End::Unexpected(Reason::CivilizationStopped) => return,
        End::Unexpected(_) => {}
    }
    // Rule 4.
    if matches!(run.handle, ToolHandle::Connected(_)) {
        return;
    }
    revive(&civilization, run.id).await;
}

/// Rules 2 to 7 of [`after`].
async fn revive(civilization: &Arc<Civilization>, key: ToolKey) {
    let holds = civilization.live.holds(key).await;
    let mut held = holds.agents.subscribe();
    loop {
        // Rule 2.
        if *held.borrow_and_update() == 0 {
            break;
        }
        // Rules 4 and 6.
        if civilization.live.tool_run(key).await.is_some() || civilization.live.eager_state(key).await.is_some() {
            break;
        }
        // Rule 3.
        match start(civilization, key).await {
            Started::Up => {
                // Rule 7.
                for agent in civilization.live.agent_runs().await {
                    let served = agent.served.lock().await;
                    if served.entry(key).is_some() {
                        served.started();
                    }
                }
                break;
            }
            Started::Gone => break,
            Started::Failed => {
                tokio::select! {
                    () = tokio::time::sleep(RETRY) => {}
                    () = unheld(&mut held) => break,
                }
            }
        }
    }
    drop(held);
    drop(holds);
    civilization.live.release_holds(key).await;
}

/// Resolves once nothing holds the tool from outside its run.
async fn unheld(held: &mut watch::Receiver<usize>) {
    while *held.borrow_and_update() > 0 {
        if held.changed().await.is_err() {
            return;
        }
    }
}

/// One start's outcome, as the retry acts on it.
enum Started {
    /// The tool's run is up.
    Up,
    /// The tool is not this retry's to start: its row is gone, or it
    /// mounts the files of an agent whose container is down.
    Gone,
    /// The store could not be read, or the container would not start:
    /// tried again after [`RETRY`].
    Failed,
}

/// One start of a held tool's container: rules 3 and 5 of [`after`].
async fn start(civilization: &Arc<Civilization>, key: ToolKey) -> Started {
    let tool = match civilization.store.acquire().await {
        Ok(mut conn) => tools::by_id(&mut conn, key, false).await,
        Err(error) => Err(error),
    };
    let tool = match tool {
        Ok(Some(tool)) => tool,
        Ok(None) => return Started::Gone,
        Err(_) => return Started::Failed,
    };
    // Rule 5.
    let mounted = if tool.declared.agent_mounts() {
        let Some(owner) = tool.owner_agent else {
            return Started::Gone;
        };
        match civilization.live.agent_run(owner).await {
            Some(agent) => Some(Mounted::of(&agent)),
            None => return Started::Gone,
        }
    } else {
        None
    };
    match deploy::tool(civilization, &tool, mounted, Cause::Restart).await {
        Ok(_) => Started::Up,
        Err(_) => Started::Failed,
    }
}
