//! A connection, from the dial taken to the end.

use std::sync::Arc;
use std::time::Instant;

use bytes::Bytes;
use diverge_sdk::daemon::agent_log::{self as log, Item};
use diverge_sdk::daemon::creator::Creator;
use diverge_sdk::daemon::endpoints::postgres::compartments::{Compartment, Kind};
use tokio::sync::mpsc::{Receiver, Sender};
use tokio::sync::watch;

use super::{AUTHENTICATION_OK, Packet, auth, cancel, dial, error_response, read_startup, relay};
use crate::containers::{self, Key};
use crate::daemon::Daemon;
use crate::database::{Holder, Making, Refusal, Scope, provisioned, scope};
use diverge_sdk::container_proxy::inside::Database;

/// Who asks for a connection, and so which compartment it reaches.
#[derive(Debug, Clone)]
pub enum Asker {
    /// A container, on its run: the compartment is the one of its
    /// three its startup packet names.
    Container(Key),
    /// A client, by a
    /// [`compartments::connect`](diverge_sdk::daemon::endpoints::postgres::compartments::connect):
    /// the compartment is the one its request named.
    Client(Client),
}

/// A client's connection, as its request was admitted.
#[derive(Debug, Clone)]
pub struct Client {
    /// Who the request was served for: the connection's holder.
    pub holder: Creator,
    /// The compartment, as the daemon names it.
    pub compartment: Compartment,
    /// What kind of container it is of.
    pub kind: Kind,
    /// Whether it was on record when the request was admitted. One
    /// that was not is made by this connection, and only while what
    /// it is of is there.
    pub made: bool,
}

impl Asker {
    /// Who holds the connection: see [`Holder`].
    pub fn holder(&self) -> Holder {
        match self {
            Asker::Container(key) => Holder::Container(*key),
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
/// 2. A container's names one of its three databases, or the
///    connection is refused as Postgres refuses a database that does
///    not exist, SQLSTATE `3D000`: a name that is none of them, no
///    name at all, and `instance` from a dependency tool whose
///    image's scope is `template`. A client's names nothing that is
///    read: its request named the compartment.
/// 3. The compartment is made if it was not.
/// 4. The database is dialled and the handshake performed as the
///    compartment's role, the container answered `AuthenticationOk`
///    and what the database said, and the rest relayed.
///
/// A failure before the relay is an `ErrorResponse` to the container,
/// in the server's words when there are any, and the end; for an
/// agent, also an `error` item in its log.
pub async fn run(
    daemon: Arc<Daemon>,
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
    let (named, parameters) = match packet {
        Packet::Startup { database, parameters } => (database, parameters),
        Packet::Cancel { process_id, secret_key } => {
            cancel::cancel(&daemon, &holder, process_id, secret_key).await;
            return;
        }
    };
    // Rules 2 and 3.
    let (scope, compartment) = match reach(&daemon, &asker, named).await {
        Ok(reached) => reached,
        Err((code, why)) => {
            let _ = to_container.send(error_response(code, &why)).await;
            note(&daemon, &holder, &why).await;
            return;
        }
    };
    // Rule 4.
    let (mut server, encrypted) = match dial::dial(&daemon.database).await {
        Ok(dialled) => dialled,
        Err(why) => {
            let _ = to_container.send(error_response("08006", &why)).await;
            note(&daemon, &holder, &why).await;
            return;
        }
    };
    let established = match auth::handshake(&mut server, encrypted, &daemon.database, &scope, parameters).await {
        Ok(established) => established,
        Err(failure) => {
            let _ = to_container.send(match failure.response {
                Some(response) => response,
                None => error_response("08006", &failure.why),
            }).await;
            note(&daemon, &holder, &failure.why).await;
            return;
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
        daemon.live.register_backend(backend, holder.clone()).await;
    }
    let opened = daemon.live.open_connection(holder, compartment).await;
    touched.send_replace(Instant::now());
    relay::relay(server, from_container, to_container, touched).await;
    daemon.live.close_connection(opened).await;
    if let Some(backend) = backend {
        daemon.live.forget_backend(backend).await;
    }
}

/// Rules 2 and 3 of [`run`]: the compartment the asker reaches, made
/// if it was not, or the SQLSTATE and the words it is refused with.
async fn reach(daemon: &Daemon, asker: &Asker, named: Option<String>) -> Result<(Arc<Scope>, Compartment), (&'static str, String)> {
    let refused = |refusal: Refusal| match refusal {
        Refusal::Absent(why) => ("3D000", why),
        Refusal::Failed(why) => ("08004", why),
    };
    match asker {
        Asker::Container(key) => {
            let named = named.unwrap_or_default();
            let Some(database) = Database::named(&named) else {
                return Err((
                    "3D000",
                    format!("database \"{named}\" does not exist: a container's databases are `instance`, `template` and `image`"),
                ));
            };
            scope(daemon, *key, database).await.map_err(refused)
        }
        Asker::Client(client) => {
            let making = Making { tool: None, of: !client.made };
            let scope = provisioned(daemon, &client.compartment, client.kind, making).await.map_err(refused)?;
            Ok((scope, client.compartment.clone()))
        }
    }
}

/// Why the connection was refused, kept in an agent's log: a
/// container's that is an agent's, and no other holder's.
async fn note(daemon: &Daemon, holder: &Holder, why: &str) {
    if let Holder::Container(Key::Agent(id)) = *holder {
        let _ = containers::append_for(
            daemon,
            id,
            Item::Error(log::Error {
                r#type: Default::default(),
                error: diverge_sdk::shared::error::Error(serde_json::json!({
                    "kind": "database",
                    "error": why,
                })),
            }),
        )
        .await;
    }
}
