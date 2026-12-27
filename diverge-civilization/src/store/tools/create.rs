//! Finding the tool an agent has, or making it.

use diverge_sdk::civilization::creator::Creator;
use diverge_sdk::shared::containers::info::Scope;
use sqlx::PgConnection;
use sqlx::types::Json;

use super::{Tool, by_scope, scope_name};
use crate::store::{AgentId, Error};

/// The tool an agent comes to have: its template, the scope its
/// template's image names, the agent, and who is making it if it has
/// to be made.
#[derive(Debug, Clone)]
pub struct Had<'a> {
    /// The tool template, by id.
    pub template: &'a str,
    /// The image's scope: whose the tool is.
    pub scope: Scope,
    /// The agent that has it: its owner, where the scope is
    /// `instance`. `None` where no agent comes to have it, a
    /// `template` one being named an authorizer.
    pub agent: Option<AgentId>,
    /// Who makes it, where it is not there.
    pub creator: &'a Creator,
}

/// The tool of the template under the owner the scope gives — the
/// agent, or nobody — found, or made now, and whether it was made.
/// A tool is there until it is deleted, so one nothing had meanwhile is
/// found. The template's lock is the caller's to hold: see
/// [`lock`](super::lock).
pub async fn find_or_create(conn: &mut PgConnection, had: &Had<'_>) -> Result<(Tool, bool), Error> {
    let owner_agent = match had.scope {
        Scope::Instance => had.agent,
        Scope::Template => None,
    };
    if let Some(found) = by_scope(conn, had.template, had.scope, owner_agent, false).await? {
        return Ok((found, false));
    }
    sqlx::query(
        "INSERT INTO diverge.tools (template, scope, owner_agent, creator) \
         VALUES ($1, $2, $3, $4) ON CONFLICT DO NOTHING",
    )
    .bind(had.template)
    .bind(scope_name(had.scope))
    .bind(owner_agent.map(|agent| agent.0))
    .bind(Json(had.creator))
    .execute(&mut *conn)
    .await?;
    let made = by_scope(conn, had.template, had.scope, owner_agent, false)
        .await?
        .ok_or_else(|| Error::Json(serde::de::Error::custom("the tool made is not there")))?;
    Ok((made, true))
}
