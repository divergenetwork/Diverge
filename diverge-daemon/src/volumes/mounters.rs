//! Which records name a volume in their mounts.

use diverge_sdk::daemon::key;
use diverge_sdk::daemon::reference;
use sqlx::PgConnection;

use crate::containers::effective::Effective;
use crate::store::agents::Agent;
use crate::store::tools::Tool;
use crate::store::{self, agents, agents_templates, tools, tools_templates};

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
/// effect for them — their template's and their own, as
/// [`Effective`] puts them together — running or not, as keys, oldest
/// record first.
///
/// A template alone is no mounter: only a record made from it mounts
/// anything, and [`templated`] is what says a template holds a
/// volume. A record whose template is not live is not counted; no
/// template is deleted while a record names it.
pub async fn mounters(conn: &mut PgConnection, volume: &reference::Volume) -> Result<(Vec<key::Agent>, Vec<key::Tool>), store::Error> {
    let agent_templates = agents_templates::all(conn).await?;
    let agents = agents::all(conn)
        .await?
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
    let tools = tools::all(conn)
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
    Ok((agents, tools))
}
