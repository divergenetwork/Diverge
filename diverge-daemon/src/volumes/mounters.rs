//! Which records name a volume in their mounts.

use diverge_sdk::daemon::key;
use diverge_sdk::daemon::reference;
use sqlx::PgConnection;

use crate::containers::effective::Effective;
use crate::store::agents::Agent;
use crate::store::tools::Tool;
use crate::store::{self, agents, agents_templates, tools, tools_templates};

/// The agents and the tools that name the volume in the mounts in
/// effect for them — their template's and their own, as
/// [`Effective`] puts them together — running or not, as keys, oldest
/// record first.
///
/// A template alone names no volume here: only a record made from it
/// mounts anything. A record whose template is not live is not
/// counted; no template is deleted while a record names it.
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
