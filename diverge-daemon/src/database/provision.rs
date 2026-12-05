//! The statements a compartment is: made, and dropped.
//!
//! Run on the daemon's own connection, as the URL's role, which holds
//! `CREATEROLE` and `CREATEDB`, on Postgres 16 or newer, and nothing
//! more. The role name is structurally `[a-z0-9_]`, so it is written
//! bare, as the role's name and as its database's; the verifier is a
//! quoted literal.
//!
//! Every statement states what is to be, whatever was there: a role of
//! the name, found in any state, is put in the daemon's. There is no
//! other path for a role an earlier daemon made.
//!
//! The making and the drop of one compartment are serialized by a
//! session advisory lock on its role, [`lock`] and [`unlock`], since a
//! database is made and dropped outside any transaction and a
//! transaction's lock would not cover it.

use postgres_protocol::escape::escape_literal;
use postgres_protocol::password::scram_sha_256;
use sqlx::{PgConnection, Row as _};

use super::lock_key;
use crate::store;

/// The oldest Postgres the daemon provisions on: 16, whose
/// `CREATEROLE` gives the role that makes another `ADMIN` over it and
/// over no role it did not make, and whose databases' `public` belongs
/// to their owner.
const MINIMUM_SERVER_VERSION: i32 = 160000;

/// Whether the daemon may provision a compartment here: Postgres 16 or
/// newer, and its role a superuser or holding both `CREATEROLE` and
/// `CREATEDB`. The lack, in a sentence, when it may not.
pub async fn capable(conn: &mut PgConnection) -> Result<Result<(), String>, store::Error> {
    let row = sqlx::query(
        "SELECT current_setting('server_version_num')::int AS version, \
         rolsuper OR rolcreaterole AS roles, rolsuper OR rolcreatedb AS databases \
         FROM pg_roles WHERE rolname = current_user",
    )
    .fetch_optional(&mut *conn)
    .await?;
    let Some(row) = row else {
        return Ok(Err("the daemon's role is not in pg_roles".to_string()));
    };
    let version: i32 = row.try_get("version")?;
    let roles: bool = row.try_get("roles")?;
    let databases: bool = row.try_get("databases")?;
    Ok(if version < MINIMUM_SERVER_VERSION {
        Err(format!("the database is Postgres {}, and a container's compartment needs Postgres 16 or newer", version / 10000))
    } else if !roles {
        Err("the daemon's role holds no CREATEROLE, so it cannot make a container's role".to_string())
    } else if !databases {
        Err("the daemon's role holds no CREATEDB, so it cannot make a container's database".to_string())
    } else {
        Ok(())
    })
}

/// Take the compartment's lock, for the session: held until [`unlock`],
/// through a transaction's commit and beyond it. Taken inside a
/// transaction, it is taken after every lock that transaction took
/// before it, which is the order every caller keeps.
pub async fn lock(conn: &mut PgConnection, role: &str) -> Result<(), store::Error> {
    sqlx::query("SELECT pg_advisory_lock($1)")
        .bind(lock_key(role))
        .execute(&mut *conn)
        .await?;
    Ok(())
}

/// Release the compartment's lock. One not held is released as
/// nothing.
pub async fn unlock(conn: &mut PgConnection, role: &str) -> Result<(), store::Error> {
    sqlx::query("SELECT pg_advisory_unlock($1)")
        .bind(lock_key(role))
        .execute(&mut *conn)
        .await?;
    Ok(())
}

/// Make the role, or find it made and put it in the daemon's state: a
/// login, a member of nothing, able to make no role and no database,
/// given the SCRAM-SHA-256 verifier of `password`, with no setting of
/// its own; and the daemon's role a member of it, with `SET`, which
/// makes a database it owns, and `INHERIT`, which drops that database,
/// what the role owns and its sessions. Inside the caller's
/// transaction, under [`lock`].
///
/// Superuser, replication and bypassing row security are stated at the
/// making and not again: only a superuser may state them of a role
/// that is there.
pub async fn role(conn: &mut PgConnection, role: &str, password: &str) -> Result<(), store::Error> {
    sqlx::query(sqlx::AssertSqlSafe(format!(
        "DO $$ BEGIN CREATE ROLE {role} LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOINHERIT NOREPLICATION NOBYPASSRLS; \
         EXCEPTION WHEN duplicate_object THEN NULL; END $$"
    )))
    .execute(&mut *conn)
    .await?;
    let verifier = escape_literal(&scram_sha_256(password.as_bytes()));
    sqlx::query(sqlx::AssertSqlSafe(format!(
        "ALTER ROLE {role} LOGIN NOCREATEDB NOCREATEROLE NOINHERIT PASSWORD {verifier}"
    )))
    .execute(&mut *conn)
    .await?;
    sqlx::query(sqlx::AssertSqlSafe(format!("ALTER ROLE {role} RESET ALL")))
        .execute(&mut *conn)
        .await?;
    sqlx::query(sqlx::AssertSqlSafe(format!("GRANT {role} TO CURRENT_USER WITH INHERIT TRUE, SET TRUE")))
        .execute(&mut *conn)
        .await?;
    Ok(())
}

/// Make the role's database, or find it made: of the role's name,
/// owned by the role, copied from `template0` so that nothing anyone
/// put in `template1` is in it, and connected to by its owner alone.
/// The owner owns its `public`, where an unqualified name lands, and
/// may make schemas of its own and the extensions Postgres trusts.
/// Outside any transaction, which `CREATE DATABASE` cannot run in,
/// after [`role`] is committed, under [`lock`].
///
/// No statement here is undone by a crash after it, so the database is
/// made taking no connection at all, and opened to them only once
/// `PUBLIC` holds nothing on it: a crash between the two leaves a
/// database no one reaches, and the next making, which runs every
/// statement again, opens it.
pub async fn database(conn: &mut PgConnection, role: &str) -> Result<(), store::Error> {
    let there = sqlx::query("SELECT 1 FROM pg_database WHERE datname = $1")
        .bind(role)
        .fetch_optional(&mut *conn)
        .await?
        .is_some();
    if !there {
        sqlx::query(sqlx::AssertSqlSafe(format!(
            "CREATE DATABASE {role} OWNER {role} TEMPLATE template0 ALLOW_CONNECTIONS false"
        )))
        .execute(&mut *conn)
        .await?;
    }
    sqlx::query(sqlx::AssertSqlSafe(format!("REVOKE ALL ON DATABASE {role} FROM PUBLIC")))
        .execute(&mut *conn)
        .await?;
    sqlx::query(sqlx::AssertSqlSafe(format!("ALTER DATABASE {role} ALLOW_CONNECTIONS true")))
        .execute(&mut *conn)
        .await?;
    Ok(())
}

/// Drop the compartment: its database, with every session of it ended
/// and everything in it; whatever else the role owns in the daemon's
/// database; then the role. Each is dropped if it is there, so a drop
/// that stopped partway is finished by the next. Outside any
/// transaction, which `DROP DATABASE` cannot run in, under [`lock`].
///
/// The daemon's role is made a member of the role first, with
/// `INHERIT`, as [`role`] makes it: what the role owns and its sessions
/// are the daemon's to drop only so.
pub async fn drop(conn: &mut PgConnection, role: &str) -> Result<(), store::Error> {
    let there = sqlx::query("SELECT 1 FROM pg_roles WHERE rolname = $1")
        .bind(role)
        .fetch_optional(&mut *conn)
        .await?
        .is_some();
    if there {
        sqlx::query(sqlx::AssertSqlSafe(format!("GRANT {role} TO CURRENT_USER WITH INHERIT TRUE, SET TRUE")))
            .execute(&mut *conn)
            .await?;
    }
    sqlx::query(sqlx::AssertSqlSafe(format!("DROP DATABASE IF EXISTS {role} WITH (FORCE)")))
        .execute(&mut *conn)
        .await?;
    if there {
        sqlx::query(sqlx::AssertSqlSafe(format!("DROP OWNED BY {role}")))
            .execute(&mut *conn)
            .await?;
        sqlx::query(sqlx::AssertSqlSafe(format!("DROP ROLE IF EXISTS {role}")))
            .execute(&mut *conn)
            .await?;
    }
    Ok(())
}
