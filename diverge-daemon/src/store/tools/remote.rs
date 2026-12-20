//! Another daemon's tool, which an agent here lists.

use chrono::{DateTime, Utc};
use diverge_sdk::daemon::creator::Creator;
use diverge_sdk::daemon::endpoints::daemons::DaemonId;
use diverge_sdk::daemon::endpoints::tools::list::server::response::{Attached, Listed};
use diverge_sdk::daemon::key;
use diverge_sdk::daemon::reference::Remote;
use diverge_sdk::shared::containers::info::{Mode, Scope};
use sqlx::postgres::PgRow;
use sqlx::types::Json;
use sqlx::{PgConnection, Row as _};

use crate::store::{Error, ToolId};

/// A tool another daemon runs, as this daemon keeps it: the template
/// it is made from there, by id, and where it is. This daemon has no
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
    /// Its mode, as the daemon that runs it told when this one first
    /// connected to it: `None` until then. The template's id is the
    /// hash of what it says, so its image's mode never changes.
    pub mode: Option<Mode>,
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
    /// How far the tool is shared on the daemon that runs it: nobody's
    /// in particular there, always. A tool that is one agent's own is
    /// reached from no other daemon.
    pub fn scope(&self) -> Scope {
        Scope::Template
    }

    /// The tool, once and for all.
    pub fn key(&self) -> key::Tool {
        key::Tool {
            template: self.template.clone(),
            owner: key::Owner::Daemon(self.remote.clone()),
        }
    }

    /// The tool as a list reports it: what this daemon knows of it —
    /// its scope, by [`scope`](Self::scope), and its mode once the
    /// daemon that runs it told one — and nothing else of what it is
    /// made from.
    pub fn report(&self, agents: Vec<Attached>, active: bool, deployed: bool) -> Listed {
        Listed {
            id: self.template.clone(),
            owner: key::Owner::Daemon(self.remote.clone()),
            mode: self.mode,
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
const SELECT: &str = "SELECT id, template, daemon, route, mode, last_deployed, last_active, created, creator FROM diverge.tools WHERE scope = 'remote'";

/// Every remote tool, in the order they were made.
pub async fn remote_all(conn: &mut PgConnection) -> Result<Vec<RemoteTool>, Error> {
    let rows = sqlx::query(sqlx::AssertSqlSafe(format!("{SELECT} ORDER BY created, id"))).fetch_all(&mut *conn).await?;
    rows.iter().map(tool).collect()
}

/// The remote tool with the id; `None` for no row, and for a tool of
/// this daemon.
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
        "{SELECT} AND template = $1 AND daemon = $2 AND route = $3"
    )))
    .bind(template)
    .bind(signed(remote.daemon))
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

/// Every remote tool on the daemon record: what keeps the record from
/// being deleted.
pub async fn remote_of_daemon(conn: &mut PgConnection, daemon: DaemonId) -> Result<Vec<RemoteTool>, Error> {
    let rows = sqlx::query(sqlx::AssertSqlSafe(format!("{SELECT} AND daemon = $1 ORDER BY created, id")))
        .bind(signed(daemon))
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
        "INSERT INTO diverge.tools (template, scope, daemon, route, creator) \
         VALUES ($1, 'remote', $2, $3, $4) ON CONFLICT DO NOTHING",
    )
    .bind(template)
    .bind(signed(remote.daemon))
    .bind(route(remote))
    .bind(Json(creator))
    .execute(&mut *conn)
    .await?;
    remote_by_place(conn, template, remote)
        .await?
        .ok_or_else(|| Error::Json(serde::de::Error::custom("the remote tool made is not there")))
}

/// Keep the remote tool's mode, as the daemon that runs it told it.
pub async fn remote_set_mode(conn: &mut PgConnection, id: ToolId, mode: Mode) -> Result<(), Error> {
    sqlx::query("UPDATE diverge.tools SET mode = $2 WHERE id = $1 AND scope = 'remote'")
        .bind(id.0)
        .bind(mode_column(mode))
        .execute(&mut *conn)
        .await?;
    Ok(())
}

/// A mode as its column holds it.
fn mode_column(mode: Mode) -> &'static str {
    match mode {
        Mode::Lazy => "lazy",
        Mode::Eager => "eager",
    }
}

/// A daemon record's ID as its column holds it: as the record's own
/// table holds it, which this column refers to — see
/// [`to_column`](crate::store::daemons::to_column). One rule for
/// every column that holds one, or an ID would name one record in
/// one table and none in another.
fn signed(daemon: DaemonId) -> i64 {
    crate::store::daemons::to_column(daemon)
}

/// A place's route as its column holds it.
fn route(remote: &Remote) -> Vec<i64> {
    remote.route.iter().map(|hop| signed(*hop)).collect()
}

/// One row of [`SELECT`].
fn tool(row: &PgRow) -> Result<RemoteTool, Error> {
    let daemon: i64 = row.try_get("daemon")?;
    let route: Vec<i64> = row.try_get("route")?;
    let mode: Option<String> = row.try_get("mode")?;
    let mode = match mode.as_deref() {
        None => None,
        Some("lazy") => Some(Mode::Lazy),
        Some("eager") => Some(Mode::Eager),
        Some(other) => return Err(Error::Json(serde::de::Error::custom(format!("`{other}` is no mode of a tool")))),
    };
    let Json(creator): Json<Creator> = row.try_get("creator")?;
    Ok(RemoteTool {
        id: ToolId(row.try_get("id")?),
        template: row.try_get("template")?,
        remote: Remote {
            daemon: crate::store::daemons::from_column(daemon),
            route: route.into_iter().map(crate::store::daemons::from_column).collect(),
        },
        mode,
        last_deployed: row.try_get("last_deployed")?,
        last_active: row.try_get("last_active")?,
        created: row.try_get("created")?,
        creator,
    })
}
