//! Another civilization's tool, which an agent here lists.

use chrono::{DateTime, Utc};
use diverge_sdk::civilization::creator::Creator;
use diverge_sdk::civilization::endpoints::civilizations::CivilizationId;
use diverge_sdk::civilization::endpoints::tools::list::server::response::{Attached, Listed};
use diverge_sdk::civilization::key;
use diverge_sdk::civilization::reference::Remote;
use diverge_sdk::shared::containers::info::Scope;
use sqlx::postgres::PgRow;
use sqlx::types::Json;
use sqlx::{PgConnection, Row as _};

use crate::store::{Error, ToolId};

/// A tool another civilization runs, as this civilization keeps it: the template
/// it is made from there, by id, and where it is. This civilization has no
/// template of it, no image and no container: it has the row, for as
/// long as an agent's record lists the tool, and what it routed into
/// the tool.
#[derive(Debug, Clone, PartialEq)]
pub struct RemoteTool {
    /// The row.
    pub id: ToolId,
    /// The tool template, by id.
    pub template: String,
    /// Where it is.
    pub remote: Remote,
    /// When the first agent's connect to it opened or the last closed.
    pub last_deployed: Option<DateTime<Utc>>,
    /// When its calls and reads in flight last began or ceased.
    pub last_active: Option<DateTime<Utc>>,
    /// When the row was made.
    pub created: DateTime<Utc>,
    /// Who made it: whoever first listed it.
    pub creator: Creator,
}

impl RemoteTool {
    /// How far the tool is shared on the civilization that runs it: nobody's
    /// in particular there, always. A tool that is one agent's own is
    /// reached from no other civilization.
    pub fn scope(&self) -> Scope {
        Scope::Template
    }

    /// The tool, once and for all.
    pub fn key(&self) -> key::Tool {
        key::Tool {
            template: self.template.clone(),
            owner: key::Owner::Civilization(self.remote.clone()),
        }
    }

    /// The tool as a list reports it: what this civilization knows of it —
    /// its scope, by [`scope`](Self::scope) — and nothing else of what
    /// it is made from. Its mode is the other civilization's to know: this
    /// one holds a lazy tool and an eager one the same way.
    pub fn report(&self, agents: Vec<Attached>, active: bool, deployed: bool) -> Listed {
        Listed {
            id: self.template.clone(),
            owner: key::Owner::Civilization(self.remote.clone()),
            mode: None,
            scope: Some(self.scope()),
            created: self.created,
            creator: self.creator.clone(),
            tags: Vec::new(),
            template: None,
            agents,
            active,
            last_active: self.last_active,
            deployed,
            last_deployed: self.last_deployed,
            run: None,
            permissions: Vec::new(),
            exposures: Vec::new(),
        }
    }
}

/// The columns of a [`RemoteTool`].
const SELECT: &str = "SELECT id, template, civilization, route, last_deployed, last_active, created, creator FROM diverge.tools WHERE scope = 'remote'";

/// Every remote tool, in the order they were made.
pub async fn remote_all(conn: &mut PgConnection) -> Result<Vec<RemoteTool>, Error> {
    let rows = sqlx::query(sqlx::AssertSqlSafe(format!("{SELECT} ORDER BY created, id"))).fetch_all(&mut *conn).await?;
    rows.iter().map(tool).collect()
}

/// The remote tool with the id; `None` for no row, and for a tool of
/// this civilization.
pub async fn remote_by_id(conn: &mut PgConnection, id: ToolId) -> Result<Option<RemoteTool>, Error> {
    let row = sqlx::query(sqlx::AssertSqlSafe(format!("{SELECT} AND id = $1")))
        .bind(id.0)
        .fetch_optional(&mut *conn)
        .await?;
    row.as_ref().map(tool).transpose()
}

/// The remote tool of the template at the place, if there is one.
pub async fn remote_by_place(conn: &mut PgConnection, template: &str, remote: &Remote) -> Result<Option<RemoteTool>, Error> {
    let row = sqlx::query(sqlx::AssertSqlSafe(format!(
        "{SELECT} AND template = $1 AND civilization = $2 AND route = $3"
    )))
    .bind(template)
    .bind(signed(remote.civilization))
    .bind(route(remote))
    .fetch_optional(&mut *conn)
    .await?;
    row.as_ref().map(tool).transpose()
}

/// Every remote tool of the template, wherever it is.
pub async fn remote_of_template(conn: &mut PgConnection, template: &str) -> Result<Vec<RemoteTool>, Error> {
    let rows = sqlx::query(sqlx::AssertSqlSafe(format!("{SELECT} AND template = $1 ORDER BY created, id FOR UPDATE")))
        .bind(template)
        .fetch_all(&mut *conn)
        .await?;
    rows.iter().map(tool).collect()
}

/// Every remote tool on the civilization record: what keeps the record from
/// being deleted.
pub async fn remote_of_civilization(conn: &mut PgConnection, civilization: CivilizationId) -> Result<Vec<RemoteTool>, Error> {
    let rows = sqlx::query(sqlx::AssertSqlSafe(format!("{SELECT} AND civilization = $1 ORDER BY created, id")))
        .bind(signed(civilization))
        .fetch_all(&mut *conn)
        .await?;
    rows.iter().map(tool).collect()
}

/// The remote tool of the template at the place, found, or made now
/// by `creator`. The template's lock is the caller's to hold: see
/// [`lock`](super::lock).
pub async fn remote_find_or_create(conn: &mut PgConnection, template: &str, remote: &Remote, creator: &Creator) -> Result<RemoteTool, Error> {
    if let Some(found) = remote_by_place(conn, template, remote).await? {
        return Ok(found);
    }
    sqlx::query(
        "INSERT INTO diverge.tools (template, scope, civilization, route, creator) \
         VALUES ($1, 'remote', $2, $3, $4) ON CONFLICT DO NOTHING",
    )
    .bind(template)
    .bind(signed(remote.civilization))
    .bind(route(remote))
    .bind(Json(creator))
    .execute(&mut *conn)
    .await?;
    remote_by_place(conn, template, remote)
        .await?
        .ok_or_else(|| Error::Json(serde::de::Error::custom("the remote tool made is not there")))
}

/// A civilization record's ID as its column holds it: as the record's own
/// table holds it, which this column refers to — see
/// [`to_column`](crate::store::civilizations::to_column). One rule for
/// every column that holds one, or an ID would name one record in
/// one table and none in another.
fn signed(civilization: CivilizationId) -> i64 {
    crate::store::civilizations::to_column(civilization)
}

/// A place's route as its column holds it.
fn route(remote: &Remote) -> Vec<i64> {
    remote.route.iter().map(|hop| signed(*hop)).collect()
}

/// One row of [`SELECT`].
fn tool(row: &PgRow) -> Result<RemoteTool, Error> {
    let civilization: i64 = row.try_get("civilization")?;
    let route: Vec<i64> = row.try_get("route")?;
    let Json(creator): Json<Creator> = row.try_get("creator")?;
    Ok(RemoteTool {
        id: ToolId(row.try_get("id")?),
        template: row.try_get("template")?,
        remote: Remote {
            civilization: crate::store::civilizations::from_column(civilization),
            route: route.into_iter().map(crate::store::civilizations::from_column).collect(),
        },
        last_deployed: row.try_get("last_deployed")?,
        last_active: row.try_get("last_active")?,
        created: row.try_get("created")?,
        creator,
    })
}
