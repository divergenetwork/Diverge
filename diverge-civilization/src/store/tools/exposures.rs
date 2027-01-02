//! Which paths are which tools', and through which door.

use std::collections::HashMap;

use diverge_sdk::civilization::expose::Door;
use sqlx::postgres::PgRow;
use sqlx::{PgConnection, Row as _};

use crate::store::{Error, ToolId};

/// The key of the lock [`lock`] takes: one for every path of the
/// civilization's.
const LOCK: i64 = 0x6578_706f_7365;

/// One path of a tool's.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct Exposed {
    /// The tool.
    pub tool: ToolId,
    /// The door a request to the path goes through.
    pub door: Door,
    /// The path.
    pub path: String,
}

/// The columns of an [`Exposed`], of the tools something has: an agent, or
/// an account or a template that names one its authorizer.
const HAD: &str = "SELECT e.tool, e.door, e.path FROM diverge.exposures e \
     WHERE (EXISTS (SELECT 1 FROM diverge.tools_holds h WHERE h.tool = e.tool) \
     OR EXISTS (SELECT 1 FROM diverge.tools_named n WHERE n.tool = e.tool))";

/// Take the lock of every path there is, until the transaction ends. Who
/// gives a tool its paths takes it first: two that give several each, in
/// different orders, then never wait for each other.
pub async fn lock(conn: &mut PgConnection) -> Result<(), Error> {
    sqlx::query("SELECT pg_advisory_xact_lock($1)").bind(LOCK).execute(&mut *conn).await?;
    Ok(())
}

/// Give the path to its tool, `place` its place among the tool's; `false`,
/// and nothing written, where it is a tool's already.
pub async fn add(conn: &mut PgConnection, exposed: &Exposed, place: i64) -> Result<bool, Error> {
    let added = sqlx::query("INSERT INTO diverge.exposures (path, tool, door, place) VALUES ($1, $2, $3, $4) ON CONFLICT (path) DO NOTHING")
        .bind(&exposed.path)
        .bind(exposed.tool.0)
        .bind(door_name(exposed.door))
        .bind(place)
        .execute(&mut *conn)
        .await?;
    Ok(added.rows_affected() == 1)
}

/// Whose the path is, where something has the tool.
pub async fn by_path(conn: &mut PgConnection, path: &str) -> Result<Option<Exposed>, Error> {
    let row = sqlx::query(sqlx::AssertSqlSafe(format!("{HAD} AND e.path = $1"))).bind(path).fetch_optional(&mut *conn).await?;
    row.as_ref().map(exposed).transpose()
}

/// The tool's paths, in order, where something has it.
pub async fn of_tool(conn: &mut PgConnection, tool: ToolId) -> Result<Vec<Exposed>, Error> {
    let rows = sqlx::query(sqlx::AssertSqlSafe(format!("{HAD} AND e.tool = $1 ORDER BY e.place"))).bind(tool.0).fetch_all(&mut *conn).await?;
    rows.iter().map(exposed).collect()
}

/// Every tool's paths, each tool's in order, of the tools something has.
pub async fn all(conn: &mut PgConnection) -> Result<HashMap<ToolId, Vec<Exposed>>, Error> {
    let rows = sqlx::query(sqlx::AssertSqlSafe(format!("{HAD} ORDER BY e.tool, e.place"))).fetch_all(&mut *conn).await?;
    let mut all: HashMap<ToolId, Vec<Exposed>> = HashMap::new();
    for row in &rows {
        let exposed = exposed(row)?;
        all.entry(exposed.tool).or_default().push(exposed);
    }
    Ok(all)
}

/// A door, as the row holds it.
fn door_name(door: Door) -> &'static str {
    match door {
        Door::Frontend => "frontend",
        Door::Api => "api",
    }
}

/// One row of [`HAD`].
fn exposed(row: &PgRow) -> Result<Exposed, Error> {
    let door: String = row.try_get("door")?;
    let door = match door.as_str() {
        "frontend" => Door::Frontend,
        "api" => Door::Api,
        _ => return Err(Error::Json(serde::de::Error::custom(format!("`{door}` is not a door")))),
    };
    Ok(Exposed { tool: ToolId(row.try_get("tool")?), door, path: row.try_get("path")? })
}
