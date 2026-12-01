//! The tables, made where absent.

use sqlx::PgPool;

/// Every statement that makes the plane's tables, in order. Each is
/// `if not exists`, so ensuring them again is nothing.
///
/// `spatial_positions` is where one agent stands now; `spatial_moves`
/// is every change of it, kept so a reader can see how a place was
/// arrived at rather than only where it ends.
const STATEMENTS: [&str; 3] = [
    "create table if not exists spatial_positions (
        agent text primary key,
        name text not null,
        x double precision not null,
        y double precision not null,
        building text,
        updated timestamptz not null default now()
    )",
    "create table if not exists spatial_moves (
        id bigserial primary key,
        agent text not null,
        name text not null,
        x double precision not null,
        y double precision not null,
        building text,
        at timestamptz not null default now()
    )",
    "create index if not exists spatial_moves_by_recency on spatial_moves (id desc)",
];

/// Make the tables where absent.
pub async fn ensure(pool: &PgPool) -> Result<(), sqlx::Error> {
    for statement in STATEMENTS {
        sqlx::query(statement).execute(pool).await?;
    }
    Ok(())
}
