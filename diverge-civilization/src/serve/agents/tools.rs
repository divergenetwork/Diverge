//! Giving an agent a tool, and taking one: each change an edit makes
//! to an agent's `tools`, made by itself.

use std::collections::BTreeMap;
use std::sync::Arc;

use diverge_sdk::civilization::endpoints::agents::edit::client::request::Listing;
use diverge_sdk::civilization::endpoints::agents::edit::server::response::ToolRefusal;
use diverge_sdk::civilization::grant::tools_templates::Attach;
use diverge_sdk::civilization::lifecycle::Cause;

use crate::containers::deploy::{self, Mounted};
use crate::containers::mcp::Kind as Served;
use crate::containers::{self, AgentRun, ToolKey, eager, images, tool_log};
use crate::civilization::{Civilization, Kind};
use crate::judge::tools_templates::Attached;
use crate::judge::{self, AgentState, Standing};
use crate::serve::reply;
use crate::store::agents::Agent;
use crate::store::{self, tools, tools_templates};

/// What a patch makes of an agent's `tools`: the keys taken, and the
/// keys added, each in order. A key's value is `{}` either way, so a
/// key is taken or added, and never changed.
pub fn changes(current: &BTreeMap<String, Listing>, result: &BTreeMap<String, Listing>) -> (Vec<String>, Vec<String>) {
    let taken = current.keys().filter(|template| !result.contains_key(*template)).cloned().collect();
    let added = result.keys().filter(|template| !current.contains_key(*template)).cloned().collect();
    (taken, added)
}

/// Who asks, of which agent, and its run if its container is up: what
/// every change is made against.
pub struct Change<'a> {
    /// The civilization.
    pub civilization: &'a Arc<Civilization>,
    /// Who asks.
    pub standing: &'a Standing,
    /// The agent.
    pub agent: &'a Agent,
    /// Whether it is active and deployed, as the grants read it.
    pub state: AgentState,
    /// Its run, while its container is up.
    pub run: Option<&'a Arc<AgentRun>>,
}

/// A store's failure, as one change's.
fn failed(error: store::Error) -> ToolRefusal {
    ToolRefusal::Error(reply::failure(&error))
}

/// Take the tool of `template`, which the agent's record lists, from
/// it. The rules:
///
/// 1. **Judged by one grant.** The caller holds `detach` over the
///    template and the agent together, else `forbidden`: see
///    [`attach`](judge::tools_templates::attach). A template that is
///    on record no more is judged by its id alone.
/// 2. **Not while the agent is in it.** A running agent with a call or
///    a read unanswered in the tool is `active`, and nothing is
///    changed. From the moment the taking is allowed until it is made
///    or fails, the tool admits no new call of the agent's.
/// 3. **Listed no more, and reaped.** Under the template's lock the
///    listing is cleared, and the tool removed if nothing has it any
///    more: see [`reap`](containers::reap). A tool the agent's program
///    declares is the agent's still.
/// 4. **Served no more.** A running agent that has the tool no more is
///    served it no more from then, told its tool list changed, lets
///    its hold on the tool go, and its session in the tool is closed.
///    One whose program declares it is served it as before.
pub async fn take(change: &Change<'_>, template: &str) -> Result<(), ToolRefusal> {
    let Change { civilization, standing, agent, state, run } = change;
    // Rule 1.
    let (record, tool) = {
        let mut conn = civilization.store.acquire().await.map_err(failed)?;
        let record = tools_templates::by_id(&mut conn, template, false).await.map_err(failed)?;
        let tool = tools::listed(&mut conn, agent.id, template).await.map_err(failed)?;
        (record, tool)
    };
    let judged = match &record {
        Some(record) => Attached::Here { record, in_use: true },
        None => Attached::Gone(template),
    };
    if !judge::tools_templates::attach(standing, Attach::Detach, judged, agent, *state) {
        return Err(ToolRefusal::Forbidden);
    }
    let Some(tool) = tool else {
        // Listed by nothing on record: nothing to take.
        return Ok(());
    };
    // Rule 2.
    if let Some(run) = run
        && !run.served.lock().await.leave(tool)
    {
        return Err(ToolRefusal::Active);
    }
    // Rule 3.
    let made = async {
        let mut tx = civilization.store.begin().await?;
        tools::lock(&mut tx, template).await?;
        tools::holds::unlist(&mut tx, tool, agent.id).await?;
        let reaped = containers::reap(civilization, &mut tx, std::slice::from_ref(&template.to_string())).await?;
        tx.commit().await?;
        Ok::<_, store::Error>(reaped)
    }
    .await;
    let reaped = match made {
        Ok(reaped) => reaped,
        Err(error) => {
            if let Some(run) = run {
                run.served.lock().await.stay(tool);
            }
            return Err(failed(error));
        }
    };
    // Rule 4.
    if let Some(run) = run
        && containers::unlisted(civilization, run, tool).await
        && let Some(served) = civilization.live.tool_run(tool).await
    {
        tool_log::close_session(&served, &run.attestation);
        tool_log::end_session(&served, &run.attestation).await;
    }
    let gone = reaped.contains(&tool);
    containers::gone(civilization, reaped).await;
    if !gone {
        eager::held(civilization, tool, Cause::Attachment).await;
        crate::exposures::sync(civilization).await;
    }
    civilization.live.changed(Kind::Agents);
    civilization.live.changed(Kind::Tools);
    Ok(())
}

/// Give the agent the tool of `template`. The rules:
///
/// 1. **Judged by one grant.** The caller holds `attach` over the
///    template and the agent together, else `forbidden`: see
///    [`attach`](judge::tools_templates::attach).
/// 2. **A template the civilization has.** The tool is made from a tool
///    template on record, else `not_found`; and the template is held
///    to what a program's declaration of it is — see
///    [`holds`](deploy::holds) — else the error.
/// 3. **The tool found, or made, and listed**, under the template's
///    lock: whose it is, is its image's scope's to say — this agent's,
///    or nobody's in particular.
/// 4. **Exposed.** What the tool exposes is opened as its template
///    says, and one that is not open is the error.
/// 5. **Deployed before it is served**, on an agent whose container is
///    up: the agent holds the tool as it holds every tool it is
///    served, the tool's run is found or started and waited for — an
///    agent's own tool that mounts its files against the agent's
///    container — and then the agent is served it, named by its
///    server, which tells the agent its tool list changed. On an agent
///    whose container is down nothing is deployed: its next start
///    deploys what it lists.
/// 6. **All of it, or none.** A change that fails after the tool was
///    listed is undone: listed no more, and the tool removed where
///    nothing else has it.
pub async fn add(change: &Change<'_>, template: &str) -> Result<(), ToolRefusal> {
    let Change { civilization, run, .. } = change;
    let (tool, kind) = here(change, template).await?;
    // Rule 4.
    crate::exposures::sync(civilization).await;
    if let Err(why) = civilization.exposures.green(tool).await {
        undo(change, template, tool).await;
        return Err(ToolRefusal::Error(reply::failure(&why)));
    }
    if kind == Served::Eager {
        eager::held(civilization, tool, Cause::Attachment).await;
    }
    // Rule 5.
    if let Some(run) = run {
        containers::hold(civilization, run, tool).await;
        let deployed = deploy::one(civilization, tool, kind, &Mounted::of(run), Cause::Attachment).await;
        let served = match deployed {
            Ok(()) => civilization.live.tool_run(tool).await.ok_or_else(|| "the tool's run ended as it started".to_string()),
            Err(error) => Err(error.to_string()),
        };
        match served {
            Ok(served) => containers::listed(run, tool, template, kind, &served).await,
            Err(why) => {
                // Rule 6.
                containers::unhold(civilization, run, tool).await;
                undo(change, template, tool).await;
                return Err(ToolRefusal::Error(reply::failure(&why)));
            }
        }
    }
    civilization.live.changed(Kind::Agents);
    civilization.live.changed(Kind::Tools);
    Ok(())
}

/// Rules 1 to 3 of [`add`]: the tool listed, and what it is.
async fn here(change: &Change<'_>, template: &str) -> Result<(ToolKey, Served), ToolRefusal> {
    let Change { civilization, standing, agent, state, .. } = change;
    // Rule 2.
    let (record, in_use) = {
        let mut conn = civilization.store.acquire().await.map_err(failed)?;
        let Some(record) = tools_templates::by_id(&mut conn, template, false).await.map_err(failed)? else {
            return Err(ToolRefusal::NotFound);
        };
        let in_use = store::in_use::tools_templates(&mut conn).await.map_err(failed)?.contains(template);
        (record, in_use)
    };
    // Rule 1.
    if !judge::tools_templates::attach(standing, Attach::Attach, Attached::Here { record: &record, in_use }, agent, *state) {
        return Err(ToolRefusal::Forbidden);
    }
    // Rule 2.
    let document = match images::document(civilization, &record.template.image).await.map_err(failed)? {
        Ok(document) => document,
        Err(why) => return Err(ToolRefusal::Error(reply::failure(&why))),
    };
    let document = match deploy::holds(&record.template, document) {
        Ok(document) => document,
        Err(why) => return Err(ToolRefusal::Error(reply::failure(&why))),
    };
    // Rule 3.
    let listed = async {
        let mut tx = civilization.store.begin().await?;
        tools::lock(&mut tx, template).await?;
        if tools_templates::by_id(&mut tx, template, false).await?.is_none() {
            return Ok(Err(ToolRefusal::NotFound));
        }
        let tool = tools::find_or_create(
            &mut tx,
            &tools::Had {
                template,
                scope: document.scope,
                agent: agent.id,
                creator: &standing.creator,
            },
        )
        .await?;
        tools::holds::list(&mut tx, tool.id, agent.id).await?;
        if let Some(why) = crate::exposures::conflicts(&mut tx, &[tool.id]).await? {
            return Ok(Err(ToolRefusal::Error(reply::failure(&why))));
        }
        tx.commit().await?;
        Ok::<_, store::Error>(Ok((tool.id, Served::of(&tool))))
    }
    .await;
    listed.map_err(failed)?
}

/// Rule 6 of [`add`]: the tool listed no more, and removed where
/// nothing else has it. A store that cannot be written leaves the
/// listing, which the agent's next start deploys or fails on.
async fn undo(change: &Change<'_>, template: &str, tool: ToolKey) {
    let Change { civilization, agent, .. } = change;
    let undone = async {
        let mut tx = civilization.store.begin().await?;
        tools::lock(&mut tx, template).await?;
        tools::holds::unlist(&mut tx, tool, agent.id).await?;
        let reaped = containers::reap(civilization, &mut tx, std::slice::from_ref(&template.to_string())).await?;
        tx.commit().await?;
        Ok::<_, store::Error>(reaped)
    }
    .await;
    let Ok(reaped) = undone else {
        return;
    };
    let gone = reaped.contains(&tool);
    containers::gone(civilization, reaped).await;
    if !gone {
        eager::held(civilization, tool, Cause::Attachment).await;
        crate::exposures::sync(civilization).await;
    }
}
