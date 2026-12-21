//! A relayed request judged, given a connection, and carried.

use std::sync::Arc;

use diverge_sdk::daemon::endpoints::ClientRequest;
use diverge_sdk::daemon::endpoints::daemons::DaemonId;
use diverge_sdk::daemon::grant::daemons::Over;
use diverge_sdk::shared::Identity;
use diverge_sdk::wire::server::scope_handle::ScopeHandle;

use super::{Place, conduit};
use crate::daemon::Daemon;
use crate::daemons;
use crate::pool::Picked;
use crate::judge::{self, Standing, Who};
use crate::serve::reply;
use crate::store;

/// Serve `request` — decoded only for its name and its refusals — on
/// the remote daemon of the record of the ID `first`, the relay's first
/// ID, carrying `bytes`, the request with that ID taken off its `relay`
/// — served there as our account the record names, which judges the
/// rest. `Forbidden`, in the request's own words, with no standing, or
/// with no `relay` grant reaching the record; the request's own `Error`
/// for no record of the ID — a record deleted and added again reaching
/// elsewhere has another ID, so an old one finds nothing — a store that cannot be read, or a
/// connection that could not be made; else the
/// conduit, to the remote's finish — or, the connection ending at any
/// frame before that, the one [`LOST`] error, then the finish. An
/// invalid request has no words and is finished with nothing, as it
/// would have been.
///
/// The connection is one of the record's pool, picked for the
/// request — see [`daemons::pick`] — and shared with whatever else is
/// open on it: the request is one scope there, and the connection
/// outlives it. A client that leaves or cancels is the remote's
/// scope let go, which sends the remote the request's own cancel:
/// see [`conduit::run`].
///
/// `place` is the request's place in the line of the daemon it is
/// relayed to, taken as it was read: it is judged beside every other,
/// and handed on in its turn, on the connection its line rides — see
/// [`Relays`](super::Relays). `None` hands it on as soon as it is
/// judged.
pub async fn serve(scope: ScopeHandle, request: &ClientRequest<'_>, bytes: Vec<u8>, first: DaemonId, place: Option<Place>, who: Who, daemon: &Arc<Daemon>) {
    let scope = Arc::new(scope);
    let mut place = place;
    let outcome = judge_and_connect(first, who, daemon, place.as_mut()).await;
    let (picked, client) = match outcome {
        Ok(judged) => judged,
        Err(Refusal::Forbidden) => {
            answer(&scope, request.forbidden()).await;
            return;
        }
        Err(Refusal::Error(error)) => {
            answer(&scope, request.error(reply::failure(&error))).await;
            return;
        }
    };
    // Whom this daemon relays for, added to the request's `via`: rule
    // 1 of `Via`. A container's request adds nothing.
    let bytes = match &client {
        Some(client) => super::vouch(bytes, client),
        None => bytes,
    };
    match conduit::run(Arc::clone(&scope), &picked, &bytes, place.as_mut()).await {
        // The client gone first is answered with nothing: nobody reads
        // its scope, whose drop finishes it.
        Ok(conduit::End::Finished) | Ok(conduit::End::Left) => {}
        Ok(conduit::End::Lost) | Err(_) => answer(&scope, request.error(reply::failure(&LOST))).await,
    }
    // The conduit is over, and the remote's scope with it: the
    // connection is the pool's.
    drop(picked);
}

/// The one error a relay ends with when the connection to the daemon
/// ends before the remote finishes the request — refused at the
/// first frame, or lost at any frame after: the same words either
/// way, as the request's own `error`, then the finish.
pub const LOST: &str = "the connection to the daemon ended before the request was answered";

/// Why a relay was not made.
enum Refusal {
    /// The caller may not relay.
    Forbidden,
    /// Something else, in words.
    Error(String),
}

/// The caller judged and a connection picked: the one every frame of
/// the relay rides — in the request's turn, where it has a place —
/// and the caller's identity, where it is a client's.
async fn judge_and_connect(first: DaemonId, who: Who, daemon: &Arc<Daemon>, place: Option<&mut Place>) -> Result<(Picked, Option<Identity>), Refusal> {
    let (record, client) = {
        let mut conn = daemon.store.acquire().await.map_err(|error| Refusal::Error(error.to_string()))?;
        let Some(standing) = Standing::of(&mut conn, who).await.map_err(|error| Refusal::Error(error.to_string()))? else {
            return Err(Refusal::Forbidden);
        };
        if !judge::daemons::holds(&standing, Over::Relay) {
            return Err(Refusal::Forbidden);
        }
        let Some(record) = store::daemons::by_id(&mut conn, first, false).await.map_err(|error| Refusal::Error(error.to_string()))? else {
            return Err(Refusal::Error(format!("no remote daemon's record has the ID `{first}`")));
        };
        let reported = record.report(daemon.live.daemon_connections(record.id).await);
        if !judge::daemons::over(&standing, Over::Relay, &reported) {
            return Err(Refusal::Forbidden);
        }
        // A client's identity; a container has none.
        (record, standing.identity.clone())
    };
    let picked = match place {
        Some(place) => {
            place.turn().await;
            place.pick(daemon, &record).await
        }
        None => daemons::pick(daemon, &record).await,
    };
    picked.map(|picked| (picked, client)).map_err(|fail| Refusal::Error(fail.to_string()))
}

/// The one answer and the finish; or the finish alone, for a request
/// with no words.
async fn answer(scope: &ScopeHandle, frame: Option<Vec<u8>>) {
    if let Some(frame) = frame {
        scope.send_response(&frame).await;
    }
    scope.send_response_finish().await;
}
