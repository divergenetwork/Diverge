//! A connection, from the dial taken to the end.

use std::sync::Arc;
use std::time::Instant;

use bytes::Bytes;
use diverge_sdk::civilization::creator::Creator;
use diverge_sdk::civilization::endpoints::postgres::compartments::{Compartment, Kind};
use tokio::sync::mpsc::{Receiver, Sender};
use tokio::sync::watch;

use super::{AUTHENTICATION_OK, Packet, auth, cancel, dial, error_response, read_startup, relay};
use crate::containers::{self, Key};
use crate::civilization::Civilization;
use crate::database::{Holder, Party, Place, Refusal, Scope, provisioned, scope};
use diverge_sdk::container_proxy::inside;

/// Who asks for a connection, and so which compartment it reaches.
#[derive(Debug, Clone)]
pub enum Asker {
    /// A container, on its run: the compartment is the one of its
    /// three that the provider's channel request names, by the
    /// listener the container's driver dialled.
    Container(Key, inside::Scope),
    /// A client, by a
    /// [`compartments::connect`](diverge_sdk::civilization::endpoints::postgres::compartments::connect):
    /// the compartment is the one its request named.
    Client(Client),
}

/// A client's connection, as its request was admitted.
#[derive(Debug, Clone)]
pub struct Client {
    /// Who the request was served for: the connection's holder.
    pub holder: Creator,
    /// The compartment, as the civilization names it.
    pub compartment: Compartment,
    /// What kind of container it is of.
    pub kind: Kind,
}

impl Asker {
    /// Who holds the connection: see [`Holder`].
    pub fn holder(&self) -> Holder {
        match self {
            Asker::Container(key, _) => Holder::Container(*key),
            Asker::Client(client) => Holder::Client(client.holder.clone()),
        }
    }
}

/// Serve one connection, a container's or a client's: everything the
/// asker writes arrives on `from_container`, everything the database
/// says goes out on `to_container`, and dropping the sender is the
/// connection closed. In order:
///
/// 1. The startup packet is read. A cancel is sent on and done.
/// 2. A container's reaches the one of its three databases its
///    channel request named, or the connection is refused as Postgres
///    refuses a database that does not exist, SQLSTATE `3D000`:
///    `instance` from a tool whose image's scope is
///    `template`. A client's reaches the compartment its request
///    named. Neither the user nor the database the startup packet
///    names is read: a connection is the compartment's one role's, in
///    its one database.
/// 3. The compartment is made if it was not.
/// 4. The database is dialled and the handshake performed as the role,
///    the container answered `AuthenticationOk` and what the database
///    said, and the rest relayed. A password the server refuses —
///    which a role that changed its own leaves the civilization holding — has
///    the role made again, once among every connection that found it
///    so, and the dial and the handshake tried once more. Both are
///    done on a turn of the [`Line`](crate::database::Line), and a
///    server with no place left is waited for there: the asker is told
///    nothing, and is out of the line once it is gone. No turn is
///    held while the role is made, which needs a connection of the
///    civilization's own.
///
/// A failure before the relay is an `ErrorResponse` to the container,
/// in the server's words when there are any, and the end; for an
/// agent, also an `error` item in its log.
pub async fn run(
    civilization: Arc<Civilization>,
    asker: Asker,
    mut from_container: Receiver<Bytes>,
    to_container: Sender<Bytes>,
    touched: watch::Sender<Instant>,
) {
    // Rule 1.
    let Some(packet) = read_startup(&mut from_container, &to_container).await else {
        return;
    };
    let holder = asker.holder();
    let parameters = match packet {
        Packet::Startup { parameters } => parameters,
        Packet::Cancel { process_id, secret_key } => {
            cancel::cancel(&civilization, &holder, process_id, secret_key).await;
            return;
        }
    };
    let refuse = |code: &'static str, why: String| {
        let to_container = to_container.clone();
        let civilization = Arc::clone(&civilization);
        let holder = holder.clone();
        async move {
            let _ = to_container.send(error_response(code, &why)).await;
            note(&civilization, &holder, &why).await;
        }
    };
    // Rules 2 and 3.
    let (mut scope, seen, compartment) = match reach(&civilization, &asker, 0).await {
        Ok(reached) => reached,
        Err((code, why)) => return refuse(code, why).await,
    };
    // Rule 4.
    let mut retried = false;
    let mut early = None;
    let (server, established, place) = loop {
        let opened = tokio::select! {
            opened = open(&civilization, &scope, &parameters) => opened,
            () = gone(&mut from_container, &mut early, &to_container) => return,
        };
        let failure = match opened {
            Ok(opened) => break opened,
            Err(failure) => failure,
        };
        if retried || !failure.password_refused() {
            let _ = to_container.send(match failure.response {
                Some(response) => response,
                None => error_response("08006", &failure.why),
            }).await;
            note(&civilization, &holder, &failure.why).await;
            return;
        }
        retried = true;
        match reach(&civilization, &asker, seen).await {
            Ok((made, _, _)) => scope = made,
            Err((code, why)) => return refuse(code, why).await,
        }
    };
    if to_container.send(Bytes::from_static(&AUTHENTICATION_OK)).await.is_err() {
        return;
    }
    for message in established.replay {
        if to_container.send(message).await.is_err() {
            return;
        }
    }
    let backend = established.backend;
    if let Some(backend) = backend {
        civilization.live.register_backend(backend, holder.clone()).await;
    }
    let opened = civilization.live.open_connection(holder, compartment).await;
    touched.send_replace(Instant::now());
    relay::relay(server, early, from_container, to_container, touched).await;
    drop(place);
    civilization.live.close_connection(opened).await;
    if let Some(backend) = backend {
        civilization.live.forget_backend(backend).await;
    }
}

/// Wait for the asker to be gone: it writes no more, or reads no more.
/// A piece it wrote before it was answered is kept in `early`, one at
/// most, for the relay to begin with; with one kept, only its reading
/// no more is seen.
async fn gone(from_container: &mut Receiver<Bytes>, early: &mut Option<Bytes>, to_container: &Sender<Bytes>) {
    let silent = async {
        if early.is_none() {
            match from_container.recv().await {
                Some(bytes) => *early = Some(bytes),
                None => return,
            }
        }
        std::future::pending().await
    };
    tokio::select! {
        () = silent => {}
        () = to_container.closed() => {}
    }
}

/// Rule 4's dial and handshake, on a turn of the line, and on the next
/// for as long as the server has no place left; with the place the
/// connection has there.
async fn open(civilization: &Civilization, scope: &Scope, parameters: &[(String, String)]) -> Result<(dial::Server, auth::Established, Place), auth::Failure> {
    let mut turn = civilization.store.line().turn(Party::Proxied).await;
    loop {
        match connect_as(civilization, scope, parameters.to_vec()).await {
            Ok((server, established)) => return Ok((server, established, turn.opened())),
            Err(failure) if failure.full() => turn = turn.refused().await,
            Err(failure) => return Err(failure),
        }
    }
}

/// The dial and the handshake, as the compartment's role into its
/// database.
async fn connect_as(civilization: &Civilization, scope: &Scope, parameters: Vec<(String, String)>) -> Result<(dial::Server, auth::Established), auth::Failure> {
    let (mut server, encrypted) = dial::dial(&civilization.database).await.map_err(auth::Failure::new)?;
    let established = auth::handshake(&mut server, encrypted, scope, parameters).await?;
    Ok((server, established))
}

/// Rules 2 and 3 of [`run`]: the compartment the asker
/// reaches, made if it was not since the making `seen`, with the
/// making's generation, or the SQLSTATE and the words it is refused
/// with.
async fn reach(civilization: &Civilization, asker: &Asker, seen: u64) -> Result<(Arc<Scope>, u64, Compartment), (&'static str, String)> {
    let refused = |refusal: Refusal| match refusal {
        Refusal::Absent(why) => ("3D000", why),
        Refusal::Failed(why) => ("08004", why),
    };
    match asker {
        Asker::Container(key, reached) => scope(civilization, *key, *reached, seen).await.map_err(refused),
        Asker::Client(client) => {
            let (scope, generation) = provisioned(civilization, &client.compartment, client.kind, None, seen).await.map_err(refused)?;
            Ok((scope, generation, client.compartment.clone()))
        }
    }
}

/// Why the connection was refused, kept in an agent's log: a
/// container's that is an agent's, and no other holder's.
async fn note(civilization: &Civilization, holder: &Holder, why: &str) {
    if let Holder::Container(Key::Agent(id)) = *holder {
        containers::append_for(
            civilization,
            id,
            crate::logs::agent_error(diverge_sdk::shared::error::Error(serde_json::json!({
                "kind": "database",
                "error": why,
            }))),
        )
        .await;
    }
}
