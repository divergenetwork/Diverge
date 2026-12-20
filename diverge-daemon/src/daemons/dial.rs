//! One connection to a remote daemon, dialled for one use.

use std::sync::Arc;

use diverge_sdk::daemon::endpoints::daemons::DaemonId;
use diverge_sdk::wire::client::handle::Handle;
use diverge_sdk::wire::connection::Connection;
use diverge_sdk::wire::handshake::{self, Handshook};
use tokio::sync::{oneshot, watch};

use super::Fail;
use crate::daemon::Daemon;
use crate::providers::{keepalive, peer_ip, url};
use crate::store::daemons::Record;

/// A connection to the remote daemon `record` names, made now, for
/// whoever asked and for nothing else. The rules:
///
/// 1. **One for each use.** Every call dials: nothing is looked up,
///    nothing is reused, and nothing is kept for the next. Two uses of
///    one record at once are two connections.
/// 2. **At the record's address.** The address is dialled as it was
///    written — a `host:port`, or a URL with a scheme of its own, as a
///    provider's is, see [`url`] — by the daemon itself. A record with
///    none is [`Fail::NoAddress`]; one nothing answers at is
///    [`Fail::Unreachable`].
/// 3. **As our account, to that daemon alone.** The handshake presents
///    the record's identity and admits only the record's remote — see
///    [`toward`](crate::judge::DaemonAuthenticator::toward). Whatever
///    else answers at the address, the address being wrong or
///    another's, is [`Fail::Refused`]: an address says where to dial,
///    and never who is there.
/// 4. **Nothing is timed.** The dial and the handshake each wait for
///    as long as they take. A remote that vanishes without closing is
///    told by the transport's own [`keepalive`], which ends the socket.
/// 5. **Counted while it is open.** The connection counts itself in as
///    it opens and out as it ends — see
///    [`Live::daemon_dialled`](crate::daemon::Live::daemon_dialled) —
///    which is the record's `connections`.
/// 6. **It ends three ways**, and its count goes with each: the
///    [`Dialled`] is dropped, which is its use over; the remote closes
///    it, or it is lost; or the record is deleted, which closes every
///    connection open to it. Whatever is open on it then ends as on a
///    socket that dropped.
pub async fn dial(daemon: &Arc<Daemon>, record: &Record) -> Result<Dialled, Fail> {
    // Rule 2.
    if record.address.is_empty() {
        return Err(Fail::NoAddress);
    }
    let socket = keepalive::connect(&url(&record.address)).await.map_err(|error| Fail::Unreachable(format!("{}: {error}", record.address)))?;
    let ip = peer_ip(&socket);
    // Rule 3.
    let authenticator = daemon.authenticator.toward(record.identity.clone(), record.daemon.clone());
    let Handshook { connection, .. } =
        handshake::connect(Connection::Outgoing(socket), &authenticator, ip).await.map_err(|error| Fail::Refused(error.to_string()))?;
    let (handle, router) = Handle::open(connection, diverge_sdk::daemon::endpoints::cancels);
    // Rule 5.
    let (closing, counted) = daemon.live.daemon_dialled(record.id).await;
    let (held, dropped) = oneshot::channel::<()>();
    let (live, id) = (Arc::clone(daemon), record.id);
    // Rule 6: the read loop, for as long as none of the three ends it.
    // Letting go of it closes the socket.
    tokio::spawn(async move {
        tokio::select! {
            _ = router.run() => {}
            _ = dropped => {}
            () = closed(closing) => {}
        }
        live.live.daemon_hung_up(id, counted).await;
    });
    Ok(Dialled { daemon: record.id, handle, _held: held })
}

/// Resolves once the record's closer says so, or is gone.
async fn closed(mut closing: watch::Receiver<bool>) {
    while !*closing.borrow_and_update() {
        if closing.changed().await.is_err() {
            return;
        }
    }
}

/// One connection to a remote daemon, for as long as it is held: see
/// [`dial`]. Dropping it ends the connection.
pub struct Dialled {
    /// The record it was dialled for, by its ID.
    pub daemon: DaemonId,
    /// What requests are put on. A clone of it does not hold the
    /// connection: only this does.
    pub handle: Handle,
    /// Held for the connection's life: let go at the drop, which the
    /// read loop hears.
    _held: oneshot::Sender<()>,
}

/// A connection is printed as the record it is to.
impl std::fmt::Debug for Dialled {
    fn fmt(&self, f: &mut std::fmt::Formatter<'_>) -> std::fmt::Result {
        f.debug_struct("Dialled").field("daemon", &self.daemon).finish_non_exhaustive()
    }
}
