//! The port: the protocol, and what the tools expose.

use std::net::SocketAddr;
use std::sync::Arc;

use axum::Router;
use axum::extract::connect_info::ConnectInfo;
use axum::extract::ws::WebSocketUpgrade;
use axum::extract::{FromRequestParts as _, Request, State};
use axum::http::StatusCode;
use axum::response::{IntoResponse, Response};
use axum::serve::ListenerExt as _;
use diverge_sdk::file_lock::Held;
use diverge_sdk::wire::connection::Connection;
use tokio::net::TcpListener;
use tokio::sync::watch;

use super::{Error, connection};
use crate::civilization::Civilization;
use crate::exposures;
use crate::providers::keepalive;

/// Listen on `port`, on every interface, until `stop` says so, each
/// request answered by [`route`]. A port that could
/// not be bound is [`Error::Bind`]. The port bound, the root's lock,
/// `held`, is stamped with this process's id: the civilization is up, and
/// nothing before this said so. A listener that stopped on its
/// own is [`Error::Serve`]. Every socket accepted has transport
/// keepalive turned on as it is accepted — see [`keepalive`] — so a
/// peer that vanished without a close is a connection that ends, and
/// every scope it had open ends with it.
///
/// When `stop` turns `true` the port is let go of at once, and no
/// connection on it is waited for. One that is waited for could keep the
/// civilization from ever stopping: a browser opens some that it may never
/// ask anything on, and a caller may never read its answer. A request to an
/// exposure ends by the same stop, and every connection with the process.
pub async fn listen(port: u16, held: &Held, mut stop: watch::Receiver<bool>, civilization: Arc<Civilization>) -> Result<(), Error> {
    let listener = TcpListener::bind(("0.0.0.0", port)).await.map_err(Error::Bind)?.tap_io(|socket| keepalive::keepalive(socket));
    held.write(std::process::id().to_string().into_bytes()).await.map_err(Error::Lock)?;
    let router = Router::new()
        .fallback(route)
        .with_state(civilization);
    tokio::select! {
        served = axum::serve(listener, router.into_make_service_with_connect_info::<SocketAddr>()) => served.map_err(Error::Serve),
        _ = stop.wait_for(|stopped| *stopped) => Ok(()),
    }
}

/// One request. The rules:
///
/// 1. **The protocol is at exactly `/`.** A WebSocket upgrade there is one
///    [`connection`], served with `civilization` for the socket's life.
///    Anything else there is answered `404`.
/// 2. **Every other path is an exposure's**, or nothing's: see
///    [`exposures::serve`], which answers it, a WebSocket upgrade included.
async fn route(State(civilization): State<Arc<Civilization>>, ConnectInfo(peer): ConnectInfo<SocketAddr>, request: Request) -> Response {
    // Rule 2.
    if request.uri().path() != "/" {
        return exposures::serve(&civilization, request).await;
    }
    // Rule 1.
    let (mut parts, _) = request.into_parts();
    let Ok(upgrade) = WebSocketUpgrade::from_request_parts(&mut parts, &()).await else {
        return exposures::status(StatusCode::NOT_FOUND);
    };
    diverge_sdk::wire::connection::sized(upgrade)
        .on_upgrade(move |socket| connection(Connection::Incoming(socket), peer.ip(), civilization))
        .into_response()
}
