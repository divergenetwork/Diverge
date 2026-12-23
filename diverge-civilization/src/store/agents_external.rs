//! This civilization's agents as other civilizations hold them: see
//! [`External`](diverge_sdk::civilization::endpoints::agents::list::server::response::External).

use chrono::{DateTime, Utc};
use diverge_sdk::civilization::endpoints::agents::list::server::response::External;
use diverge_sdk::civilization::reference::Remote;
use sqlx::{PgConnection, Row as _};

use crate::store::Error;
use crate::store::civilizations::{from_column, to_column};

/// One record: an agent, by template and index, held on the civilization at
/// the end of `remote`.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct Record {
    pub template: String,
    pub index: u64,
    pub remote: Remote,
    pub expires: Option<DateTime<Utc>>,
    pub pending: bool,
    pub error: Option<String>,
}

impl Record {
    /// As an agents item reports it.
    pub fn report(&self) -> External {
        External { civilization: self.remote.civilization, route: self.remote.route.clone(), expires: self.expires, pending: self.pending, error: self.error.clone() }
    }
}

/// The pair a record is of: the agent, and the civilization and route.
#[derive(Debug, Clone, PartialEq, Eq, Hash)]
pub struct Pair {
    pub template: String,
    pub index: u64,
    pub remote: Remote,
}

const SELECT: &str = "SELECT template, index, civilization, route, expires, pending, error FROM diverge.agents_external";

fn record(row: &sqlx::postgres::PgRow) -> Result<Record, Error> {
    let index: i64 = row.try_get("index")?;
    let civilization: i64 = row.try_get("civilization")?;
    let route: Vec<i64> = row.try_get("route")?;
    Ok(Record {
        template: row.try_get("template")?,
        index: u64::try_from(index).unwrap_or_default(),
        remote: Remote { civilization: from_column(civilization), route: route.into_iter().map(from_column).collect() },
        expires: row.try_get("expires")?,
        pending: row.try_get("pending")?,
        error: row.try_get("error")?,
    })
}

fn signed(index: u64) -> i64 {
    i64::try_from(index).unwrap_or(i64::MAX)
}

fn route(remote: &Remote) -> Vec<i64> {
    remote.route.iter().map(|hop| to_column(*hop)).collect()
}

/// Every record, by agent, then civilization and route.
pub async fn all(conn: &mut PgConnection) -> Result<Vec<Record>, Error> {
    let rows = sqlx::query(sqlx::AssertSqlSafe(format!("{SELECT} ORDER BY template, index, civilization, route"))).fetch_all(&mut *conn).await?;
    rows.iter().map(record).collect()
}

/// The records of one agent.
pub async fn of_agent(conn: &mut PgConnection, template: &str, index: u64) -> Result<Vec<Record>, Error> {
    let rows = sqlx::query(sqlx::AssertSqlSafe(format!("{SELECT} WHERE template = $1 AND index = $2 ORDER BY civilization, route")))
        .bind(template)
        .bind(signed(index))
        .fetch_all(&mut *conn)
        .await?;
    rows.iter().map(record).collect()
}

/// The record of `pair`, if any.
pub async fn find(conn: &mut PgConnection, pair: &Pair) -> Result<Option<Record>, Error> {
    let row = sqlx::query(sqlx::AssertSqlSafe(format!("{SELECT} WHERE template = $1 AND index = $2 AND civilization = $3 AND route = $4")))
        .bind(&pair.template)
        .bind(signed(pair.index))
        .bind(to_column(pair.remote.civilization))
        .bind(route(&pair.remote))
        .fetch_optional(&mut *conn)
        .await?;
    row.as_ref().map(record).transpose()
}

/// The record of `pair`, made where there is none, and marked pending:
/// the other civilization is to be brought in step.
pub async fn want(conn: &mut PgConnection, pair: &Pair) -> Result<(), Error> {
    sqlx::query(
        "INSERT INTO diverge.agents_external (template, index, civilization, route, pending) VALUES ($1, $2, $3, $4, true) \
         ON CONFLICT (template, index, civilization, route) DO UPDATE SET pending = true",
    )
    .bind(&pair.template)
    .bind(signed(pair.index))
    .bind(to_column(pair.remote.civilization))
    .bind(route(&pair.remote))
    .execute(&mut *conn)
    .await?;
    Ok(())
}

/// The record of `pair` in step, its lease there ending at `expires`.
pub async fn synced(conn: &mut PgConnection, pair: &Pair, expires: DateTime<Utc>) -> Result<(), Error> {
    sqlx::query(
        "INSERT INTO diverge.agents_external (template, index, civilization, route, expires, pending, error) VALUES ($1, $2, $3, $4, $5, false, NULL) \
         ON CONFLICT (template, index, civilization, route) DO UPDATE SET expires = EXCLUDED.expires, pending = false, error = NULL",
    )
    .bind(&pair.template)
    .bind(signed(pair.index))
    .bind(to_column(pair.remote.civilization))
    .bind(route(&pair.remote))
    .bind(expires)
    .execute(&mut *conn)
    .await?;
    Ok(())
}

/// The record of `pair` still to be brought in step, the last attempt
/// having failed with `error`. Nothing where there is no record.
pub async fn failed(conn: &mut PgConnection, pair: &Pair, error: &str) -> Result<(), Error> {
    sqlx::query("UPDATE diverge.agents_external SET pending = true, error = $5 WHERE template = $1 AND index = $2 AND civilization = $3 AND route = $4")
        .bind(&pair.template)
        .bind(signed(pair.index))
        .bind(to_column(pair.remote.civilization))
        .bind(route(&pair.remote))
        .bind(error)
        .execute(&mut *conn)
        .await?;
    Ok(())
}

/// The record of `pair` gone. Whether there was one.
pub async fn delete(conn: &mut PgConnection, pair: &Pair) -> Result<bool, Error> {
    let done = sqlx::query("DELETE FROM diverge.agents_external WHERE template = $1 AND index = $2 AND civilization = $3 AND route = $4")
        .bind(&pair.template)
        .bind(signed(pair.index))
        .bind(to_column(pair.remote.civilization))
        .bind(route(&pair.remote))
        .execute(&mut *conn)
        .await?;
    Ok(done.rows_affected() > 0)
}

/// Every record whose lease there ended by `now`, as last answered.
pub async fn expired(conn: &mut PgConnection, now: DateTime<Utc>) -> Result<Vec<Record>, Error> {
    let rows = sqlx::query(sqlx::AssertSqlSafe(format!("{SELECT} WHERE expires IS NOT NULL AND expires <= $1"))).bind(now).fetch_all(&mut *conn).await?;
    rows.iter().map(record).collect()
}

/// The tools of the civilization and route of `pair` that the agent of
/// `pair` lists, by tool template id, sorted: what the other civilization is
/// to hold attached. Empty for an agent that is gone.
pub async fn desired(conn: &mut PgConnection, pair: &Pair) -> Result<Vec<String>, Error> {
    Ok(sqlx::query_scalar(
        "SELECT t.template FROM diverge.tools t \
         JOIN diverge.tools_holds h ON h.tool = t.id \
         JOIN diverge.agents a ON a.id = h.agent \
         WHERE a.template = $1 AND a.index = $2 AND h.listed AND t.scope = 'remote' AND t.civilization = $3 AND t.route = $4 \
         ORDER BY t.template",
    )
    .bind(&pair.template)
    .bind(signed(pair.index))
    .bind(to_column(pair.remote.civilization))
    .bind(route(&pair.remote))
    .fetch_all(&mut *conn)
    .await?)
}

/// Every pair some agent lists a tool of: what a sync at the civilization's
/// start looks at beside the records.
pub async fn listed_pairs(conn: &mut PgConnection) -> Result<Vec<Pair>, Error> {
    let rows = sqlx::query(
        "SELECT DISTINCT a.template, a.index, t.civilization, t.route FROM diverge.tools t \
         JOIN diverge.tools_holds h ON h.tool = t.id \
         JOIN diverge.agents a ON a.id = h.agent \
         WHERE h.listed AND t.scope = 'remote'",
    )
    .fetch_all(&mut *conn)
    .await?;
    rows.iter()
        .map(|row| {
            let index: i64 = row.try_get("index")?;
            let civilization: i64 = row.try_get("civilization")?;
            let route: Vec<i64> = row.try_get("route")?;
            Ok(Pair { template: row.try_get("template")?, index: u64::try_from(index).unwrap_or_default(), remote: Remote { civilization: from_column(civilization), route: route.into_iter().map(from_column).collect() } })
        })
        .collect()
}
