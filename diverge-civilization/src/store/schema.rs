//! The DDL, applied at every start.

use sqlx::PgConnection;

use super::Error;

/// The schema, as `schema.sql` beside this file states it.
const SCHEMA: &str = include_str!("schema.sql");

/// Apply the schema on `conn`: made whole in a fresh database, and
/// nothing done in one that has it, since every statement is
/// idempotent. A database another version made is not supported, and
/// nothing asks whether this is one.
pub async fn apply(conn: &mut PgConnection) -> Result<(), Error> {
    sqlx::raw_sql(SCHEMA).execute(&mut *conn).await?;
    Ok(())
}
