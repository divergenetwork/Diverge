//! The agents accounts hold here: see
//! [`accounts agents`](diverge_sdk::civilization::endpoints::accounts::agents).

use chrono::{DateTime, Utc};
use diverge_sdk::civilization::creator::Creator;
use diverge_sdk::civilization::endpoints::accounts::agents::list::server::response::{Agent, Attached};
use diverge_sdk::shared::Identity;
use diverge_sdk::shared::mcp::attestation::AccountAgent;
use sqlx::types::Json;
use sqlx::{PgConnection, Row as _};

use crate::store::{Error, ToolId};

/// How long a lease lasts from its create or its last renew.
pub const LEASE: chrono::Duration = chrono::Duration::days(7);

/// One record's id.
#[derive(Debug, Clone, Copy, PartialEq, Eq, Hash)]
pub struct HeldId(pub i64);

/// One agent an account holds, as stored.
#[derive(Debug, Clone)]
pub struct Held {
    pub id: HeldId,
    /// The identity that holds it.
    pub holder: Identity,
    pub agent: AccountAgent,
    /// The tools attached, by id and by template, sorted by template.
    pub tools: Vec<(ToolId, String)>,
    pub expires: DateTime<Utc>,
    pub tags: Vec<String>,
    pub created: DateTime<Utc>,
    pub creator: Creator,
}

impl Held {
    /// As a list reports it, `connected` saying of each tool attached
    /// whether a connect for the agent is open on it.
    pub fn report(&self, connected: impl Fn(ToolId) -> bool) -> Agent {
        Agent {
            identity: self.holder.clone(),
            agent: self.agent.clone(),
            tools: self.tools.iter().map(|(tool, template)| (template.clone(), Attached { connected: connected(*tool) })).collect(),
            expires: self.expires,
            tags: self.tags.clone(),
            created: self.created,
            creator: self.creator.clone(),
        }
    }
}

/// The columns and the attached tools, grouped.
const SELECT: &str = "SELECT a.id, a.issuer, a.subject, a.civilization_issuer, a.civilization_subject, a.template, a.index, a.expires, a.tags, a.created, a.creator, \
    COALESCE(array_agg(t.id ORDER BY t.template) FILTER (WHERE t.id IS NOT NULL), '{}') AS tool_ids, \
    COALESCE(array_agg(t.template ORDER BY t.template) FILTER (WHERE t.id IS NOT NULL), '{}') AS tool_templates \
    FROM diverge.accounts_agents a \
    LEFT JOIN diverge.accounts_agents_tools at ON at.agent = a.id \
    LEFT JOIN diverge.tools t ON t.id = at.tool";

/// The grouping and the order every read ends with.
const GROUP: &str = "GROUP BY a.id ORDER BY a.created, a.id";

fn held(row: &sqlx::postgres::PgRow) -> Result<Held, Error> {
    let Json(creator): Json<Creator> = row.try_get("creator")?;
    let ids: Vec<i64> = row.try_get("tool_ids")?;
    let templates: Vec<String> = row.try_get("tool_templates")?;
    let index: i64 = row.try_get("index")?;
    Ok(Held {
        id: HeldId(row.try_get("id")?),
        holder: Identity { issuer: row.try_get("issuer")?, subject: row.try_get("subject")? },
        agent: AccountAgent {
            civilization_issuer: row.try_get("civilization_issuer")?,
            civilization_subject: row.try_get("civilization_subject")?,
            template: row.try_get("template")?,
            index: u64::try_from(index).unwrap_or_default(),
        },
        tools: ids.into_iter().map(ToolId).zip(templates).collect(),
        expires: row.try_get("expires")?,
        tags: row.try_get("tags")?,
        created: row.try_get("created")?,
        creator,
    })
}

fn index(agent: &AccountAgent) -> i64 {
    i64::try_from(agent.index).unwrap_or(i64::MAX)
}

/// Every record, oldest created first.
pub async fn all(conn: &mut PgConnection) -> Result<Vec<Held>, Error> {
    let rows = sqlx::query(sqlx::AssertSqlSafe(format!("{SELECT} {GROUP}"))).fetch_all(&mut *conn).await?;
    rows.iter().map(held).collect()
}

/// Every record `holder` holds.
pub async fn of_holder(conn: &mut PgConnection, holder: &Identity) -> Result<Vec<Held>, Error> {
    let rows = sqlx::query(sqlx::AssertSqlSafe(format!("{SELECT} WHERE a.issuer = $1 AND a.subject = $2 {GROUP}")))
        .bind(&holder.issuer)
        .bind(&holder.subject)
        .fetch_all(&mut *conn)
        .await?;
    rows.iter().map(held).collect()
}

/// The record `holder` holds of `agent`, if any. With `lock`, its row
/// is locked for the transaction first.
pub async fn find(conn: &mut PgConnection, holder: &Identity, agent: &AccountAgent, lock: bool) -> Result<Option<Held>, Error> {
    if lock {
        let locked = sqlx::query(
            "SELECT id FROM diverge.accounts_agents WHERE issuer = $1 AND subject = $2 AND civilization_issuer = $3 AND civilization_subject = $4 AND template = $5 AND index = $6 FOR UPDATE",
        )
        .bind(&holder.issuer)
        .bind(&holder.subject)
        .bind(&agent.civilization_issuer)
        .bind(&agent.civilization_subject)
        .bind(&agent.template)
        .bind(index(agent))
        .fetch_optional(&mut *conn)
        .await?;
        if locked.is_none() {
            return Ok(None);
        }
    }
    let row = sqlx::query(sqlx::AssertSqlSafe(format!(
        "{SELECT} WHERE a.issuer = $1 AND a.subject = $2 AND a.civilization_issuer = $3 AND a.civilization_subject = $4 AND a.template = $5 AND a.index = $6 {GROUP}"
    )))
    .bind(&holder.issuer)
    .bind(&holder.subject)
    .bind(&agent.civilization_issuer)
    .bind(&agent.civilization_subject)
    .bind(&agent.template)
    .bind(index(agent))
    .fetch_optional(&mut *conn)
    .await?;
    row.as_ref().map(held).transpose()
}

/// Make the record, its lease from now, or renew it where `holder`
/// holds it already: when the lease now ends, and whether it was made.
pub async fn create(conn: &mut PgConnection, holder: &Identity, agent: &AccountAgent, creator: &Creator) -> Result<(DateTime<Utc>, bool), Error> {
    let expires = Utc::now() + LEASE;
    let row = sqlx::query(
        "INSERT INTO diverge.accounts_agents (issuer, subject, civilization_issuer, civilization_subject, template, index, expires, creator) \
         VALUES ($1, $2, $3, $4, $5, $6, $7, $8) \
         ON CONFLICT (issuer, subject, civilization_issuer, civilization_subject, template, index) DO UPDATE SET expires = EXCLUDED.expires \
         RETURNING (xmax = 0) AS made",
    )
    .bind(&holder.issuer)
    .bind(&holder.subject)
    .bind(&agent.civilization_issuer)
    .bind(&agent.civilization_subject)
    .bind(&agent.template)
    .bind(index(agent))
    .bind(expires)
    .bind(Json(creator))
    .fetch_one(&mut *conn)
    .await?;
    Ok((expires, row.try_get("made")?))
}

/// Renew the record: its lease from now. When it now ends.
pub async fn renew(conn: &mut PgConnection, id: HeldId) -> Result<DateTime<Utc>, Error> {
    let expires = Utc::now() + LEASE;
    sqlx::query("UPDATE diverge.accounts_agents SET expires = $2 WHERE id = $1").bind(id.0).bind(expires).execute(&mut *conn).await?;
    Ok(expires)
}

/// Delete the record, with every tool attached to it.
pub async fn delete(conn: &mut PgConnection, id: HeldId) -> Result<(), Error> {
    sqlx::query("DELETE FROM diverge.accounts_agents WHERE id = $1").bind(id.0).execute(&mut *conn).await?;
    Ok(())
}

/// Make the record's tags exactly `tags`, sorted and deduplicated.
pub async fn set_tags(conn: &mut PgConnection, id: HeldId, tags: &[String]) -> Result<(), Error> {
    sqlx::query("UPDATE diverge.accounts_agents SET tags = $2 WHERE id = $1").bind(id.0).bind(tags).execute(&mut *conn).await?;
    Ok(())
}

/// Attach `tool` to the record; one attached already stays so.
pub async fn attach(conn: &mut PgConnection, id: HeldId, tool: ToolId) -> Result<(), Error> {
    sqlx::query("INSERT INTO diverge.accounts_agents_tools (agent, tool) VALUES ($1, $2) ON CONFLICT DO NOTHING")
        .bind(id.0)
        .bind(tool.0)
        .execute(&mut *conn)
        .await?;
    Ok(())
}

/// Detach `tool` from the record; one not attached stays so.
pub async fn detach(conn: &mut PgConnection, id: HeldId, tool: ToolId) -> Result<(), Error> {
    sqlx::query("DELETE FROM diverge.accounts_agents_tools WHERE agent = $1 AND tool = $2").bind(id.0).bind(tool.0).execute(&mut *conn).await?;
    Ok(())
}

/// Whether `holder` holds `agent` with `tool` attached.
pub async fn attached(conn: &mut PgConnection, holder: &Identity, agent: &AccountAgent, tool: ToolId) -> Result<bool, Error> {
    let row = sqlx::query(
        "SELECT EXISTS (SELECT 1 FROM diverge.accounts_agents a JOIN diverge.accounts_agents_tools at ON at.agent = a.id \
         WHERE a.issuer = $1 AND a.subject = $2 AND a.civilization_issuer = $3 AND a.civilization_subject = $4 AND a.template = $5 AND a.index = $6 AND at.tool = $7) AS attached",
    )
    .bind(&holder.issuer)
    .bind(&holder.subject)
    .bind(&agent.civilization_issuer)
    .bind(&agent.civilization_subject)
    .bind(&agent.template)
    .bind(index(agent))
    .bind(tool.0)
    .fetch_one(&mut *conn)
    .await?;
    Ok(row.try_get("attached")?)
}

/// Whether any record has `tool` attached.
pub async fn has(conn: &mut PgConnection, tool: ToolId) -> Result<bool, Error> {
    let row = sqlx::query("SELECT EXISTS (SELECT 1 FROM diverge.accounts_agents_tools WHERE tool = $1) AS had").bind(tool.0).fetch_one(&mut *conn).await?;
    Ok(row.try_get("had")?)
}

/// Every record whose lease has ended by `now`.
pub async fn expired(conn: &mut PgConnection, now: DateTime<Utc>) -> Result<Vec<Held>, Error> {
    let rows = sqlx::query(sqlx::AssertSqlSafe(format!("{SELECT} WHERE a.expires <= $1 {GROUP}"))).bind(now).fetch_all(&mut *conn).await?;
    rows.iter().map(held).collect()
}

/// When the next lease ends, if any record is held.
pub async fn next_expiry(conn: &mut PgConnection) -> Result<Option<DateTime<Utc>>, Error> {
    let row = sqlx::query("SELECT min(expires) AS next FROM diverge.accounts_agents").fetch_one(&mut *conn).await?;
    Ok(row.try_get("next")?)
}

/// Which of `held`'s tools a connect for the agent is open on now:
/// what [`Held::report`] is given.
pub async fn connected(civilization: &crate::civilization::Civilization, held: &Held) -> std::collections::HashSet<ToolId> {
    let mut open = std::collections::HashSet::new();
    for (tool, _) in &held.tools {
        if civilization.live.tool_connected_for(*tool, &held.holder, &held.agent).await {
            open.insert(*tool);
        }
    }
    open
}
