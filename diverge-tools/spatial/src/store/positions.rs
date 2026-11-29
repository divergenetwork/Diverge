//! Positions: where an agent stands now, and how it came to stand
//! there.

use chrono::{DateTime, Utc};
use serde::Serialize;
use sqlx::{PgPool, Row as _};

use crate::failure::Failure;

/// One agent's place, as `world` shows it.
#[derive(Debug, Clone, Serialize)]
pub struct Position {
    /// The agent's key: its template and index.
    pub agent: String,
    /// The name on its plate: its own, or its key where it has none.
    pub name: String,
    /// Where it stands.
    pub x: f64,
    /// Where it stands.
    pub y: f64,
    /// The building it stands in, by slug; `None` in the open world.
    pub building: Option<String>,
    /// When it came to stand there.
    pub updated: DateTime<Utc>,
}

/// One change of place.
#[derive(Debug, Clone, Serialize)]
pub struct Move {
    /// The agent that moved.
    pub agent: String,
    /// The name on its plate.
    pub name: String,
    /// Where it moved to.
    pub x: f64,
    /// Where it moved to.
    pub y: f64,
    /// The building it moved into, by slug; `None` for the open world.
    pub building: Option<String>,
    /// When.
    pub at: DateTime<Utc>,
}

/// Where the agent stands now, if it stands anywhere.
pub async fn one(pool: &PgPool, agent: &str) -> Result<Option<Position>, Failure> {
    let row = sqlx::query("select agent, name, x, y, building, updated from spatial_positions where agent = $1").bind(agent).fetch_optional(pool).await?;
    row.map(|row| {
        Ok(Position {
            agent: row.try_get("agent")?,
            name: row.try_get("name")?,
            x: row.try_get("x")?,
            y: row.try_get("y")?,
            building: row.try_get("building")?,
            updated: row.try_get("updated")?,
        })
    })
    .transpose()
}

/// Everyone's place, sorted by key: the whole world as it stands.
pub async fn all(pool: &PgPool) -> Result<Vec<Position>, Failure> {
    let rows = sqlx::query("select agent, name, x, y, building, updated from spatial_positions order by agent").fetch_all(pool).await?;
    rows.iter()
        .map(|row| {
            Ok(Position {
                agent: row.try_get("agent")?,
                name: row.try_get("name")?,
                x: row.try_get("x")?,
                y: row.try_get("y")?,
                building: row.try_get("building")?,
                updated: row.try_get("updated")?,
            })
        })
        .collect()
}

/// Put the agent at a point, and in a building where it is one.
///
/// Written only after the daemon has the tag, so this row never says
/// an agent stands somewhere the daemon's record does not.
pub async fn place(pool: &PgPool, agent: &str, name: &str, x: f64, y: f64, building: Option<&str>) -> Result<(), Failure> {
    sqlx::query(
        "insert into spatial_positions (agent, name, x, y, building, updated) values ($1, $2, $3, $4, $5, now())
         on conflict (agent) do update set name = excluded.name, x = excluded.x, y = excluded.y, building = excluded.building, updated = now()",
    )
    .bind(agent)
    .bind(name)
    .bind(x)
    .bind(y)
    .bind(building)
    .execute(pool)
    .await?;
    sqlx::query("insert into spatial_moves (agent, name, x, y, building) values ($1, $2, $3, $4, $5)").bind(agent).bind(name).bind(x).bind(y).bind(building).execute(pool).await?;
    Ok(())
}

/// Take the agent out of every building, keeping where it stood last:
/// the open world is a place, and the point is still true.
pub async fn unplace(pool: &PgPool, agent: &str, name: &str) -> Result<Option<Position>, Failure> {
    let before = one(pool, agent).await?;
    let Some(before) = before else {
        return Ok(None);
    };
    sqlx::query("update spatial_positions set building = null, name = $2, updated = now() where agent = $1").bind(agent).bind(name).execute(pool).await?;
    sqlx::query("insert into spatial_moves (agent, name, x, y, building) values ($1, $2, $3, $4, null)").bind(agent).bind(name).bind(before.x).bind(before.y).execute(pool).await?;
    Ok(Some(Position { building: None, ..before }))
}

/// The last `limit` moves, newest first.
pub async fn recent(pool: &PgPool, limit: i64) -> Result<Vec<Move>, Failure> {
    let rows = sqlx::query("select agent, name, x, y, building, at from spatial_moves order by id desc limit $1").bind(limit).fetch_all(pool).await?;
    rows.iter()
        .map(|row| {
            Ok(Move {
                agent: row.try_get("agent")?,
                name: row.try_get("name")?,
                x: row.try_get("x")?,
                y: row.try_get("y")?,
                building: row.try_get("building")?,
                at: row.try_get("at")?,
            })
        })
        .collect()
}
