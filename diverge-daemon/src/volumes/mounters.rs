//! Which records name a volume in their mounts.

use diverge_sdk::daemon::key;
use diverge_sdk::daemon::reference;
use sqlx::PgConnection;

use crate::containers::effective::Effective;
use crate::store::agents::Agent;
use crate::store::tools::Tool;
use crate::store::{self, agents, agents_templates, dependency_tools, tools, tools_templates};

/// Whether a live template of either family names the volume in its
/// own provider's volume mounts or in a FUSE mount of its own. Such a
/// template holds the volume whether or not anything was made from
/// it: the volume is deleted only after the template is.
pub async fn templated(conn: &mut PgConnection, volume: &reference::Volume) -> Result<bool, store::Error> {
    let named = |effective: Effective| effective.volumes().contains(volume);
    for record in agents_templates::all(conn).await? {
        if named(Effective::of(&record.template, None, &[], &[], &[])) {
            return Ok(true);
        }
    }
    for record in tools_templates::all(conn).await? {
        if named(Effective::of(&record.template, None, &[], &[], &[])) {
            return Ok(true);
        }
    }
    Ok(false)
}

/// The agents and the tools that name the volume in the mounts in
/// effect for them, running or not, as keys: the agents, oldest
/// record first; then the standalone tools, oldest first; then the
/// dependency tools. The rules:
///
/// 1. **An agent or a standalone tool** names what its template names
///    and what it names of its own, as [`Effective`] puts them
///    together. A template alone is no mounter: only a record made
///    from it mounts anything, and [`templated`] is what says a
///    template holds a volume. A record whose template is not live is
///    not counted; no template is deleted while a record names it.
/// 2. **A dependency tool** names what its template names, and is
///    counted only while some agent's latest registration declares
///    it: while it has an attachment. One no agent declares any more
///    keeps its record and mounts nothing here, so its volumes are
///    free to delete.
pub async fn mounters(conn: &mut PgConnection, volume: &reference::Volume) -> Result<(Vec<key::Agent>, Vec<key::Tool>), store::Error> {
    // Rule 1.
    let agent_templates = agents_templates::all(conn).await?;
    let records = agents::all(conn).await?;
    let agents = records
        .iter()
        .filter(|agent| {
            agent_templates
                .iter()
                .find(|template| template.id == agent.template)
                .is_some_and(|template| Effective::of_agent(&template.template, agent).volumes().contains(volume))
        })
        .map(Agent::key)
        .collect();
    let tool_templates = tools_templates::all(conn).await?;
    let mut tools: Vec<key::Tool> = tools::all(conn)
        .await?
        .iter()
        .filter(|tool| {
            tool_templates
                .iter()
                .find(|template| template.id == tool.template)
                .is_some_and(|template| Effective::of_tool(&template.template, tool).volumes().contains(volume))
        })
        .map(Tool::key)
        .collect();
    // Rule 2.
    let attachments = dependency_tools::attachments::all(conn).await?;
    for tool in dependency_tools::all(conn).await? {
        if !attachments.iter().any(|attachment| attachment.tool == tool.id) {
            continue;
        }
        if !Effective::of_dependency(&tool.declared).volumes().contains(volume) {
            continue;
        }
        let owner = records.iter().find(|agent| Some(agent.id) == tool.owner_agent);
        if let Some(key) = tool.key(owner) {
            tools.push(key);
        }
    }
    Ok((agents, tools))
}
