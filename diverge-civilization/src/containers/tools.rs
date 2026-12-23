//! One run per tool: deployed for the first thing that uses it,
//! held up as [`idle_tool`](super::idle_tool) states, and undeployed by
//! its idle clock `idle_seconds` after the last hold left and its last
//! use.

use std::sync::Arc;

use diverge_sdk::civilization::lifecycle::Cause;

use super::deploy::Mounted;
use super::{StartError, ToolHandle, ToolKey, ToolRun, connects, deploy, eager, start};
use crate::civilization::Civilization;
use crate::store::tools::{self, Where};
use crate::store::{AgentId, agents};

/// The tool's run: deployed now if it was not running,
/// `cause` being what deployed it, and touched if it was. Nothing is
/// held by this: whoever uses the run takes the hold its use is — an
/// [`Inflight`](super::Inflight) guard, a file use, an agent's hold. The
/// rules, by what the tool is:
///
/// 1. **Running.** The run live under its row is the answer, claimed:
///    touched under the gate its idle clock decides under — see
///    [`ToolRun::claim`](super::ToolRun::claim).
/// 1a. **Ending.** A run live under its row whose end is said already —
///    its idle clock ran out as this use came — is waited for until it
///    is gone, and the tool is then started again by the rules below.
/// 2. **Gone.** A row that is not on record is
///    [`StartError::Gone`], and so is a tool of one agent whose agent
///    is not on record.
/// 3. **Another civilization's.** Nothing is run here: the connect of the
///    agent it is used for — `user` — is found open or opened, as
///    [`connects::open`] states, and the tool's run is the one that
///    connect is kept in. Used for no agent, it is
///    [`StartError::Gone`]: another civilization's tool is reached as an
///    agent that lists it, and no other way.
/// 4. **Eager, with an agent that has it.** It is kept by its
///    supervisor, which starts it: who has it is read anew, and
///    its next start is waited for.
/// 5. **Eager with none, or lazy of the `template` scope.**
///    Deployed alone, with no mount.
/// 6. **Lazy of the `instance` scope, mounting nothing.** Deployed
///    alone, its agent left as it is.
/// 7. **Lazy of the `instance` scope, mounting its agent's files.**
///    Its agent's container is what its mounts are served from, so
///    the agent is started first if it is down — the ordinary start,
///    which deploys every tool the agent has, this one among them if
///    it still has it. Then, in order:
///    the run live under the row is the answer; an agent that no
///    longer has the tool is served it no more, and the answer is
///    [`StartError::Gone`]; otherwise — the agent was up already and
///    the tool had gone idle — it is deployed now, mounting from the
///    agent's run. Its run holds a use on its agent's run for as long
///    as it is up.
pub async fn use_tool(civilization: &Arc<Civilization>, id: ToolKey, cause: Cause) -> Result<Arc<ToolRun>, StartError> {
    use_tool_as(civilization, id, None, cause).await
}

/// [`use_tool`], for the agent `user` where the use is one agent's:
/// what rule 3 opens the connect of.
pub async fn use_tool_as(civilization: &Arc<Civilization>, id: ToolKey, user: Option<AgentId>, cause: Cause) -> Result<Arc<ToolRun>, StartError> {
    // Rule 1: a tool of this civilization's. Another civilization's is running
    // for an agent only where that agent's connect is open: rule 3.
    if let Some(run) = civilization.live.tool_run(id).await
        && !matches!(run.handle, ToolHandle::Connected(_))
    {
        if run.claim().await {
            return Ok(run);
        }
        // Rule 1a: a run being taken down — its idle clock ran out
        // as this use came — is waited out, and the tool started
        // again below, so the use is put to a run that stays.
        run.gone().await;
    }
    // Rules 2 and 3.
    let found = {
        let mut conn = civilization.store.acquire().await?;
        match tools::where_is(&mut conn, id).await? {
            None => return Err(StartError::Gone),
            Some(Where::Remote) => match (tools::remote_by_id(&mut conn, id).await?, user) {
                (Some(remote), Some(user)) => {
                    drop(conn);
                    return connects::open(civilization, &remote, user, cause).await.map(|(run, _)| run);
                }
                _ => return Err(StartError::Gone),
            },
            Some(Where::Here) => tools::by_id(&mut conn, id, false).await?,
        }
    };
    let Some(tool) = found else {
        return Err(StartError::Gone);
    };
    if tool.is_eager() {
        eager::held(civilization, id, cause).await;
        // Rule 4.
        if civilization.live.eager_state(id).await.is_some() {
            eager::up(civilization, id).await.map_err(StartError::Run)?;
            return civilization.live.tool_run(id).await.ok_or_else(|| StartError::Run("the eager tool is not running now".to_string()));
        }
        // Rule 5.
        return deploy::tool(civilization, &tool, None, cause).await;
    }
    // Rules 5 and 6.
    if !tool.declared.agent_mounts() {
        return deploy::tool(civilization, &tool, None, cause).await;
    }
    // Rule 7.
    let Some(owner) = tool.owner_agent else {
        return Err(StartError::Gone);
    };
    let agent = {
        let mut conn = civilization.store.acquire().await?;
        agents::by_id(&mut conn, owner, false).await?
    };
    let Some(agent) = agent else {
        return Err(StartError::Gone);
    };
    let agent = start::agent_for(Arc::clone(civilization), agent, Cause::DependencyTool).await?;
    if let Some(run) = civilization.live.tool_run(id).await {
        run.touch();
        return Ok(run);
    }
    let had = {
        let mut conn = civilization.store.acquire().await?;
        match tools::by_id(&mut conn, id, false).await? {
            Some(tool) => tools::holds::of(&mut conn, id, owner).await?.is_some().then_some(tool),
            None => None,
        }
    };
    let Some(tool) = had else {
        return Err(StartError::Gone);
    };
    deploy::tool(civilization, &tool, Some(Mounted::of(&agent)), cause).await
}
