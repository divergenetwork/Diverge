//! The remote daemons kept as their records say, and a connection to
//! one picked for a use.

use std::sync::Arc;

use diverge_sdk::daemon::endpoints::daemons::DaemonId;

use super::{Fail, Remote};
use crate::daemon::Daemon;
use crate::pool::Picked;
use crate::store::daemons::Record;
use crate::store::{self, daemons};

/// A connection to the remote daemon `record` names, picked for one
/// use: what it opens its scope on. The rules:
///
/// 1. **Picked, never dialled.** The connection is one of the
///    record's pool — see [`Remote`] and [`pool`](crate::pool) for
///    which — and is shared with whatever else is open on it. Only
///    while the pool is in bootstrap is one opened for the use, by the
///    pool.
/// 2. **A use never makes a pool.** A record with no address has
///    none, [`Fail::NoAddress`]; one whose pool is gone — deleted a
///    moment ago — or has no connection to give is [`Fail::Down`],
///    with why, at once.
/// 3. **Held until the use's scope is open**: see [`Picked`]. The
///    scope is then what keeps the connection, and ending the scope —
///    answered, cancelled, or let go — is how the use ends. No use
///    closes a connection.
/// 4. **A connection lost ends every use on it**, each as its own
///    scope ending.
pub async fn pick(daemon: &Arc<Daemon>, record: &Record) -> Result<Picked, Fail> {
    // Rule 2.
    if record.address.is_empty() {
        return Err(Fail::NoAddress);
    }
    let Some(remote) = daemon.live.remote(record.id).await else {
        return Err(Fail::Down("its record was deleted".to_string()));
    };
    remote.pool.pick().await.map_err(|down| Fail::Down(down.0))
}

/// The connection numbered `number` to the remote daemon of `record`,
/// where it is still open: see [`Pool::pick_number`](crate::pool::Pool::pick_number).
/// `None` where it has left, or the record's daemon is kept no more.
pub async fn pick_number(daemon: &Arc<Daemon>, record: &Record, number: u64) -> Option<Picked> {
    daemon.live.remote(record.id).await?.pool.pick_number(number).await
}

/// Begin every remote daemon a record with an address names: what the
/// daemon does once at start.
pub async fn start_all(daemon: &Arc<Daemon>) -> Result<(), store::Error> {
    let records = {
        let mut conn = daemon.store.acquire().await?;
        daemons::all(&mut conn).await?
    };
    for record in records.iter().filter(|record| !record.address.is_empty()) {
        keep(daemon, record).await;
    }
    Ok(())
}

/// End every remote daemon: the daemon is stopping.
pub async fn stop_all(daemon: &Arc<Daemon>) {
    for remote in daemon.live.drain_remotes().await {
        remote.end(daemon).await;
    }
}

/// The remote of `record`, which has an address: the one the daemon
/// has, or one begun now.
async fn keep(daemon: &Arc<Daemon>, record: &Record) -> Arc<Remote> {
    daemon.live.keep_remote(record.id, || Remote::start(daemon, record)).await
}

/// A change to the record `id`, committed, taking effect on its
/// connections. The rules:
///
/// 0. **One at a time, off the record as it stands.** The record is
///    read here, after the change was committed, by one change at a
///    time: so of two changes to one record, whichever is applied
///    last applied the record as it is. Where the store cannot be
///    read, `known` is applied in its place: the record as whoever
///    changed it left it, `None` for one it deleted.
/// 1. **No record, or one with no address, has no remote.** The
///    remote is taken out of what is live first, so no use picks a
///    connection of it from then, and then every connection to it is
///    closed: whatever is open on one ends as on a socket that
///    dropped. A connection being dialled meanwhile finds the pool
///    closed, and is closed.
/// 2. **A record with an address has one**, begun where the daemon
///    had none: the record was just added, or just given an address.
/// 3. **A changed address is where the next connection is dialled**,
///    and those dialled at the one before are retired: see
///    [`Remote::readdress`].
pub async fn reconcile(daemon: &Arc<Daemon>, id: DaemonId, known: Option<Record>) {
    // Rule 0.
    let _one = daemon.live.reconciling.lock().await;
    let record = match daemon.store.acquire().await {
        Ok(mut conn) => daemons::by_id(&mut conn, id, false).await,
        Err(error) => Err(error),
    };
    let record = record.unwrap_or(known);
    match record.as_ref().filter(|record| !record.address.is_empty()) {
        // Rule 1.
        None => {
            if let Some(remote) = daemon.live.drop_remote(id).await {
                remote.end(daemon).await;
            }
        }
        // Rules 2 and 3.
        Some(record) => keep(daemon, record).await.readdress(&record.address).await,
    }
}
