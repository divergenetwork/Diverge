//! Changing a remote daemon's record: its description.

use diverge_sdk::daemon::endpoints::daemons::edit::client::request;
use diverge_sdk::daemon::endpoints::daemons::edit::server::response::Frame;
use diverge_sdk::daemon::grant::daemons::Over;
use diverge_sdk::wire::server::scope_handle::ScopeHandle;

use std::sync::Arc;

use crate::daemon::{Daemon, Kind};
use crate::judge::{self, Standing, Who};
use crate::serve::reply;
use crate::store;

/// Answer the request and finish the scope.
pub async fn handle(scope: ScopeHandle, frame: request::Frame, who: Who, daemon: &Arc<Daemon>) {
    let answer = match serve(frame, who, daemon).await {
        Ok(answer) => answer,
        Err(error) => Frame::Error(reply::failure(&error)),
    };
    reply::reply(&scope, &answer).await;
    scope.send_response_finish().await;
}

/// `Forbidden` with no `edit` grant at all; `NotFound`; `Forbidden` for
/// a record the grants do not reach; else the record's description
/// and its address changed, each where one is given, and the lists
/// told. What the record reaches and as whom is its ID and never
/// changes. A new address is where the next connection is dialled:
/// every connection open to the old one is retired — picked for a
/// new use only where there is no other, and closed once nothing is
/// open on it, or at once where the daemon's `max` leaves no room for
/// another beside it — and what is open on one goes on to its own end. An
/// address taken away is every connection closed; one given to a
/// record that had none is connections kept from now. See
/// [`reconcile`](crate::daemons::reconcile).
async fn serve(frame: request::Frame, who: Who, daemon: &Arc<Daemon>) -> Result<Frame, store::Error> {
    let mut tx = daemon.store.begin().await?;
    let Some(standing) = Standing::of(&mut tx, who).await? else {
        return Ok(Frame::Forbidden);
    };
    if !judge::daemons::holds(&standing, Over::Edit) {
        return Ok(Frame::Forbidden);
    }
    let Some(record) = store::daemons::by_id(&mut tx, frame.id, true).await? else {
        return Ok(Frame::NotFound);
    };
    let reported = record.report(daemon.live.daemon_connections(record.id).await);
    if !judge::daemons::over(&standing, Over::Edit, &reported) {
        return Ok(Frame::Forbidden);
    }
    let mut record = record;
    if frame.description.is_some() || frame.address.is_some() {
        if let Some(description) = frame.description {
            record.description = description;
        }
        if let Some(address) = frame.address {
            record.address = address;
        }
        store::daemons::edit(&mut tx, record.id, &record.description, &record.address).await?;
    }
    tx.commit().await?;
    let id = record.id;
    crate::daemons::reconcile(daemon, id, Some(record)).await;
    daemon.live.changed(Kind::Daemons);
    Ok(Frame::Edited)
}
