//! The provider's port: a WebSocket upgrade accepted at any path.

use std::net::SocketAddr;
use std::sync::Arc;

use axum::Router;
use axum::extract::connect_info::ConnectInfo;
use axum::extract::ws::WebSocketUpgrade;
use axum::extract::State;
use axum::response::{IntoResponse, Response};
use axum::serve::ListenerExt as _;
use diverge_sdk::wire::connection::Connection;
use tokio::net::TcpListener;
use tokio::sync::watch;

use super::{Error, Provider};
use crate::protocol::keepalive;

/// `port` bound, on every interface.
pub async fn bind(port: u16) -> Result<TcpListener, Error> {
    TcpListener::bind(("0.0.0.0", port)).await.map_err(Error::Bind)
}

/// Listen on `listener`, the provider's port, until `stop` says so: every
/// request at every path is a WebSocket upgrade, and each
/// upgrade is one connection served by [`Provider::accept`]. A request
/// that is none is answered as axum answers one. When `stop` turns `true` the
/// port is let go of at once, and no connection on it is waited for: one on
/// which nothing was ever asked would keep the provider from ever stopping.
/// What was upgraded is every connection's own to
/// close, on the same stop. Every socket accepted has transport
/// keepalive turned on as it is accepted — see [`keepalive`] — so a
/// peer that vanished without a close is a connection that ends.
pub async fn listen(provider: Arc<Provider>, listener: TcpListener, mut stop: watch::Receiver<bool>) -> Result<(), Error> {
    let listener = listener.tap_io(|socket| keepalive::keepalive(socket));
    let router = Router::new()
        .fallback(accept)
        .with_state(provider);
    tokio::select! {
        served = axum::serve(listener, router.into_make_service_with_connect_info::<SocketAddr>()) => served.map_err(Error::Serve),
        _ = stop.wait_for(|stopped| *stopped) => Ok(()),
    }
}

/// One upgrade: the peer's address kept for the protocol, and the socket
/// handed over once the upgrade is done. The connection is served in
/// the task axum runs the upgrade in.
async fn accept(
    State(provider): State<Arc<Provider>>,
    ConnectInfo(peer): ConnectInfo<SocketAddr>,
    upgrade: WebSocketUpgrade,
) -> Response {
    diverge_sdk::wire::connection::sized(upgrade)
        .on_upgrade(move |socket| async move {
            provider.accept(Connection::Incoming(socket), peer.ip()).await;
        })
        .into_response()
}
