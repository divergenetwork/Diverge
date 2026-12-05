//! A compartment as it is live: the password in memory, and the role
//! and its database made once per daemon life; and its drop.

use std::sync::Arc;

use diverge_sdk::container_proxy::inside::Database;
use diverge_sdk::daemon::endpoints::postgres::compartments::Compartment;
use rand::Rng as _;
use sqlx::PgConnection;
use tokio::sync::OnceCell;

use diverge_sdk::daemon::endpoints::postgres::compartments::Kind as Of;

use super::{dependency_template, kind_of, lock_key, provision, reached, role_of};
use crate::containers::{Key, ToolKey};
use crate::daemon::{Daemon, Kind};
use crate::store::{self, DependencyToolId, Store, dependencies, dependency_tools, postgres_compartments};

/// One compartment's role, live: its name, the password the daemon
/// minted for this daemon's life, and whether the role has been made —
/// or found made and given this password — since the start. One per
/// role, whichever container asks: a role two containers reach has one
/// password, or each would take the other's away.
#[derive(Debug)]
pub struct Scope {
    /// The role, and its database.
    pub role: String,
    /// The password, hex of thirty-two random bytes; in memory only.
    pub password: String,
    ready: OnceCell<()>,
}

impl Scope {
    /// A role not yet made this daemon life, with a fresh password.
    pub fn new(role: String) -> Scope {
        let mut bytes = [0u8; 32];
        rand::rng().fill_bytes(&mut bytes);
        Scope {
            role,
            password: hex::encode(bytes),
            ready: OnceCell::new(),
        }
    }
}

/// Why a container was given no compartment.
#[derive(Debug)]
pub enum Refusal {
    /// There is no such database: a container whose image's scope is
    /// `template` named `instance`, or what a compartment made from
    /// outside its container would be of is not there. Told as
    /// Postgres tells a database that does not exist.
    Absent(String),
    /// The compartment could not be made: a record gone, a role that
    /// cannot provision, the store.
    Failed(String),
}

/// The compartment the container's connection reaches, made if it was
/// not this daemon life: what the container reaches looked up, the
/// compartment the database names taken — or refused, where the
/// container has none — and made, by [`provisioned`], with the
/// container's own row looked for where it is a dependency tool's.
/// Only the compartment named is made: the container's other two are
/// left as they are, made or not.
pub async fn scope(daemon: &Daemon, key: Key, database: Database) -> Result<(Arc<Scope>, Compartment), Refusal> {
    let failed = |error: store::Error| Refusal::Failed(error.to_string());
    let reached = {
        let mut conn = daemon.store.acquire().await.map_err(failed)?;
        reached(&mut conn, key)
            .await
            .map_err(failed)?
            .ok_or_else(|| Refusal::Failed("the container's record is gone".to_string()))?
    };
    let Some(compartment) = reached.of(database).cloned() else {
        return Err(Refusal::Absent(format!(
            "database \"{}\" does not exist: a dependency tool whose image's scope is `template` runs for no one agent, and has `template` and `image` alone",
            database.name()
        )));
    };
    let tool = match key {
        Key::Tool(ToolKey::Dependency(id)) => Some(id),
        _ => None,
    };
    let scope = provisioned(daemon, &compartment, reached.kind, Making { tool, of: false }).await?;
    Ok((scope, compartment))
}

/// What a making looks for, under its lock, before it makes.
#[derive(Debug, Clone, Copy)]
pub struct Making {
    /// The dependency tool whose container asks, whose row must be
    /// there: rule 2 of [`provisioned`]. None for any other asker.
    pub tool: Option<DependencyToolId>,
    /// Whether what the compartment is of must be there: rule 3. Set
    /// for a compartment made from outside its container, which no
    /// container's record vouches for.
    pub of: bool,
}

/// The compartment's role, live, the compartment made if it was not
/// this daemon life: the daemon's role checked able, the compartment
/// put on record, and the statements run once — a pool opening many
/// connections at once waits on the first. The one making there is,
/// whoever asks: a container's first connection, a client's, or a
/// create. The rules:
///
/// 1. **A dependency template's body is locked first**, for the
///    transaction, where the compartment is that template's
///    `template` or a tool of its `instance`
///    ([`dependency_template`]): a removal of the template's tools for
///    having nothing to keep them — see
///    [`delete_unkept`](dependency_tools::delete_unkept) — holds the
///    same lock, so a tool is either gone before the compartment is
///    made, or kept by it.
/// 2. **A dependency tool's container makes one only while its row is
///    there** (`making.tool`): gone, the making is refused.
/// 3. **One made from outside its container is made only while what
///    it is of is there** (`making.of`), looked for again here, under
///    the lock, by [`kind_of`]: gone, it is
///    [`Absent`](Refusal::Absent).
/// 4. **A compartment made already this daemon life is found, and
///    nothing is looked for**: it is on record, and stays so until it
///    is removed, which forgets it here.
pub async fn provisioned(daemon: &Daemon, compartment: &Compartment, kind: Of, making: Making) -> Result<Arc<Scope>, Refusal> {
    let failed = |error: store::Error| Refusal::Failed(error.to_string());
    let scope = daemon.live.scope(role_of(compartment)).await;
    scope
        .ready
        .get_or_try_init(|| async {
            let mut conn = daemon.store.acquire().await.map_err(failed)?;
            let made = make(&mut conn, compartment, kind, making, &scope).await;
            // Released whichever way the making went. A connection that
            // could not release it is closed, which releases it, rather
            // than given back to the pool holding it.
            if provision::unlock(&mut conn, &scope.role).await.is_err() {
                conn.close_on_drop();
            }
            made?;
            daemon.live.changed(Kind::PostgresCompartments);
            Ok::<(), Refusal>(())
        })
        .await?;
    Ok(scope)
}

/// The making of [`provisioned`], on one connection, the rules checked
/// in its transaction and the compartment's lock taken there, after
/// the dependency template's, the order a removal takes them in; the
/// record and the role committed; then the database made, which no
/// transaction may hold. A compartment still to be dropped is dropped
/// first, under the lock, and the making begun again, so that what is
/// made is never what a drop pending since before it then takes. The
/// lock is the caller's to release.
async fn make(conn: &mut PgConnection, compartment: &Compartment, kind: Of, making: Making, scope: &Scope) -> Result<(), Refusal> {
    let failed = |error: store::Error| Refusal::Failed(error.to_string());
    loop {
        let mut tx = sqlx::Connection::begin(&mut *conn).await.map_err(|error| failed(error.into()))?;
        provision::capable(&mut tx).await.map_err(failed)?.map_err(Refusal::Failed)?;
        // Rule 1.
        if let Some(template) = dependency_template(compartment) {
            dependencies::lock(&mut tx, template).await.map_err(failed)?;
        }
        // Rule 2.
        if let Some(id) = making.tool {
            if dependency_tools::by_id(&mut tx, id, false).await.map_err(failed)?.is_none() {
                return Err(Refusal::Failed("the container's record is gone".to_string()));
            }
        }
        // Rule 3.
        if making.of && kind_of(&mut tx, compartment).await.map_err(failed)?.is_none() {
            return Err(Refusal::Absent("what the compartment would be of is not there".to_string()));
        }
        provision::lock(&mut tx, &scope.role).await.map_err(failed)?;
        if postgres_compartments::is_dropping(&mut tx, &scope.role).await.map_err(failed)? {
            tx.rollback().await.map_err(|error| failed(error.into()))?;
            let dropped = finish_drop(conn, &scope.role).await;
            provision::unlock(conn, &scope.role).await.map_err(failed)?;
            dropped.map_err(failed)?;
            continue;
        }
        postgres_compartments::register(&mut tx, compartment, kind).await.map_err(failed)?;
        provision::role(&mut tx, &scope.role, &scope.password).await.map_err(failed)?;
        tx.commit().await.map_err(|error| failed(error.into()))?;
        provision::database(conn, &scope.role).await.map_err(failed)?;
        return Ok(());
    }
}

/// Remove the compartment, in the caller's transaction: its record
/// gone, its role put among those still to be dropped, its password
/// forgotten. The drop of its database and its role is
/// [`drop_pending`]'s, once the caller has committed: `DROP DATABASE`
/// runs in no transaction. It takes the compartment's lock for the
/// transaction, so a making under way finishes before the record goes.
/// One that was never made, or is on no record, is put among those to
/// drop all the same, which drops what there is of it and nothing
/// else.
pub async fn remove(daemon: &Daemon, conn: &mut PgConnection, compartment: &Compartment) -> Result<(), store::Error> {
    let role = role_of(compartment);
    sqlx::query("SELECT pg_advisory_xact_lock($1)")
        .bind(lock_key(&role))
        .execute(&mut *conn)
        .await?;
    postgres_compartments::delete(conn, &role).await?;
    daemon.live.forget_scope(&role).await;
    Ok(())
}

/// Drop every compartment still to be dropped: its database, what its
/// role owns, its role, each under its lock, and then it is no longer
/// to be. Run after each removal is committed, and at the daemon's
/// start for what a crash left. One that fails stays to be dropped,
/// and the next run tries it again; the first failure is answered
/// once every one has been tried.
pub async fn drop_pending(store: &Store) -> Result<(), store::Error> {
    let mut conn = store.acquire().await?;
    let mut first = None;
    for role in postgres_compartments::dropping(&mut conn).await? {
        let locked = provision::lock(&mut conn, &role).await;
        let dropped = match locked {
            Ok(()) => finish_drop(&mut conn, &role).await,
            Err(error) => Err(error),
        };
        // A connection that could not release the lock is closed,
        // which releases it, rather than given back to the pool
        // holding it, and the run ends there.
        if let Err(error) = provision::unlock(&mut conn, &role).await {
            conn.close_on_drop();
            return Err(error);
        }
        if let Err(error) = dropped {
            first.get_or_insert(error);
        }
    }
    first.map_or(Ok(()), Err)
}

/// One compartment's drop, under its lock: nothing where another drop
/// took it out already.
async fn finish_drop(conn: &mut PgConnection, role: &str) -> Result<(), store::Error> {
    if !postgres_compartments::is_dropping(conn, role).await? {
        return Ok(());
    }
    provision::drop(conn, role).await?;
    postgres_compartments::dropped(conn, role).await
}
