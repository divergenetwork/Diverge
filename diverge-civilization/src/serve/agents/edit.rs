//! Editing an agent: a patch to its name and its tools — while
//! its container runs, to its tools alone. Nothing of its
//! template's is reached.

use std::sync::Arc;

use diverge_sdk::civilization::endpoints::agents::edit::client::request::{self, Editable};
use diverge_sdk::civilization::endpoints::agents::edit::server::response::{Frame, ToolFailure};
use diverge_sdk::civilization::grant::agents::Over;
use diverge_sdk::civilization::grant::tools_templates::Attach;
use diverge_sdk::wire::server::scope_handle::ScopeHandle;

use super::tools::{self, Change};
use super::state;
use crate::containers::{Key, Starting};
use crate::civilization::{Civilization, Kind};
use crate::judge::{self, Standing, Who};
use crate::serve::inner;
use crate::serve::reply;
use crate::store::agents::Agent;
use crate::store::{self, agents};

/// Answer the edit and finish the scope.
pub async fn handle(scope: ScopeHandle, frame: request::Frame, who: Who, civilization: &Arc<Civilization>) {
    let answer = match serve(frame, who, civilization).await {
        Ok(answer) => answer,
        Err(error) => Frame::Error(reply::failure(&error)),
    };
    reply::reply(&scope, &answer).await;
    scope.send_response_finish().await;
}

/// The edit, whole. The rules, in the order they are answered:
///
/// 1. **Held at all.** `Forbidden` where the caller holds no `edit`
///    grant over agents and no `attach` or `detach` grant over tool
///    templates: no patch of its could be allowed.
/// 2. `NotFound` for an agent that is none.
/// 3. **One at a time.** The agent's start lock is taken, and held to
///    the end: an edit and a start of one agent are made one after
///    the other, so that a start reads the agent's tools as an edit
///    left them and an edit finds the run a start left. Then the
///    run's edit lock, where it runs: two edits of one running agent
///    are made one after the other, the second patching what the
///    first persisted.
/// 4. **The patch, applied to the record as it is now.** One that
///    cannot be applied, or whose result is not an agent's editable
///    members, is the `patch` error.
/// 5. **Everything but the tools, first and whole** — the name: judged by `edit` over the agent, else
///    `Forbidden`, and made as [`rename`] states. Where it is not
///    made — any answer of its but `Edited` — that is the edit's
///    answer, and nothing of the tools is touched. A patch that
///    changes nothing at all is judged the same way.
/// 6. **Then each tool, by itself**: every entry the patch takes, as
///    [`take`](tools::take) states, then every entry it adds, as
///    [`add`](tools::add) states, each judged by its own grant. One
///    that is refused or fails is left as it was; the rest are made.
/// 7. `Edited` where every one was made, else `PartlyEdited`, naming
///    each that was not, and why.
async fn serve(frame: request::Frame, who: Who, civilization: &Arc<Civilization>) -> Result<Frame, store::Error> {
    let (standing, id) = {
        let mut conn = civilization.store.acquire().await?;
        let Some(standing) = Standing::of(&mut conn, who).await? else {
            return Ok(Frame::Forbidden);
        };
        // Rule 1.
        let held = judge::agents::holds(&standing, Over::Edit)
            || judge::tools_templates::holds_attach(&standing, Attach::Attach)
            || judge::tools_templates::holds_attach(&standing, Attach::Detach);
        if !held {
            return Ok(Frame::Forbidden);
        }
        // Rule 2.
        let Some(agent) = agents::by_reference(&mut conn, &frame.agent, false).await? else {
            return Ok(Frame::NotFound);
        };
        (standing, agent.id)
    };
    // Rule 3.
    let _starting = Starting::hold(civilization, Key::Agent(id)).await;
    let run = civilization.live.agent_run(id).await;
    let locked = run.clone();
    let _edits = match &locked {
        Some(run) => Some(run.edits.lock().await),
        None => None,
    };
    // Rule 4.
    let agent = {
        let mut conn = civilization.store.acquire().await?;
        match agents::by_id(&mut conn, id, false).await? {
            Some(agent) => agent,
            None => return Ok(Frame::NotFound),
        }
    };
    let current = Editable {
        name: agent.name.clone(),
        tools: agent.tools.clone(),
    };
    let result = match inner::patched(&current, &frame.patch) {
        Ok(result) => result,
        Err(what) => return Ok(Frame::Error(reply::patch(&what))),
    };
    let state = state(civilization, agent.id).await;
    let (taken, added) = tools::changes(&current.tools, &result.tools);
    let renamed = result.name != current.name;
    // Rule 5.
    if renamed || (taken.is_empty() && added.is_empty()) {
        if !judge::agents::over(&standing, Over::Edit, &agent, state) {
            return Ok(Frame::Forbidden);
        }
        match rename(civilization, &agent, run.is_some(), result.name).await? {
            Frame::Edited => {}
            answer => return Ok(answer),
        }
    }
    // Rule 6.
    let change = Change {
        civilization,
        standing: &standing,
        agent: &agent,
        state,
        run: run.as_ref(),
    };
    let mut failed = Vec::new();
    for template in taken {
        if let Err(reason) = tools::take(&change, &template).await {
            failed.push(ToolFailure { template, reason });
        }
    }
    for template in added {
        if let Err(reason) = tools::add(&change, &template).await {
            failed.push(ToolFailure { template, reason });
        }
    }
    // Rule 7.
    Ok(if failed.is_empty() { Frame::Edited } else { Frame::PartlyEdited { failed } })
}

/// Everything of an edit but the tools: the agent named `name`, or
/// left with none, for an agent the caller may edit. The rules:
///
/// 1. A name that is the agent's already is `Edited`, nothing done.
/// 2. `Active`, and nothing changed, while the agent's container runs:
///    `running`.
/// 3. `InUse` for a name another agent has, and nothing changed.
/// 4. The name changes hands under the name guard, from the write to
///    the commit: rule 8 of [`Arrivals`](crate::containers::Arrivals).
async fn rename(civilization: &Arc<Civilization>, agent: &Agent, running: bool, name: Option<String>) -> Result<Frame, store::Error> {
    // Rule 1.
    if name == agent.name {
        return Ok(Frame::Edited);
    }
    // Rule 2.
    if running {
        return Ok(Frame::Active);
    }
    let mut tx = civilization.store.begin().await?;
    // The row locked for the write: the record was read under the
    // start lock, which every edit and every start of the agent holds.
    if agents::by_id(&mut tx, agent.id, true).await?.is_none() {
        return Ok(Frame::NotFound);
    }
    // Rule 4: taken with the transaction in hand, and nothing is
    // acquired under it.
    let _renaming = civilization.live.arrivals.renaming().await;
    // Rule 3.
    if let agents::Updated::InUse = agents::rename(&mut tx, agent.id, name.as_deref()).await? {
        return Ok(Frame::InUse);
    }
    tx.commit().await?;
    civilization.live.renamed(agent.id, name).await;
    civilization.live.changed(Kind::Agents);
    Ok(Frame::Edited)
}
