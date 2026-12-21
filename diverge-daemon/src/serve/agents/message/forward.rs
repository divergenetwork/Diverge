//! A message for an account's agent, sent over the connect held for it.

use std::sync::Arc;

use diverge_sdk::daemon::creator::{Client, Creator};
use diverge_sdk::daemon::endpoints::agents::message::client::request::{self, Account};
use diverge_sdk::daemon::endpoints::agents::message::server::response::Frame;
use diverge_sdk::daemon::endpoints::logs::server::response::Entry;
use diverge_sdk::daemon::endpoints::tools::connect::server::channel_request;
use diverge_sdk::daemon::reference;
use diverge_sdk::shared::mcp::attestation::ConnectedAgent;
use diverge_sdk::wire::decode::Decode as _;
use diverge_sdk::wire::encode::{Encode as _, Writer};
use diverge_sdk::wire::server::answer::{Answer, answer};
use diverge_sdk::wire::server::channel::Channel;
use diverge_sdk::wire::server::scope_handle::ScopeHandle;

use super::watch::Last;
use crate::containers::{Arrival, Target, events};
use crate::daemon::Daemon;
use crate::judge::{Container, Declared, Standing, Who};
use crate::serve::reply;
use crate::store::ToolId;

/// The tool whose own container `who` is, if it is one's: the only
/// requester a message for an account's agent is taken from.
pub fn asking_tool(who: &Who) -> Option<ToolId> {
    match who {
        Who::Container(Declared { container: Container::Tool(tool), .. }) => Some(*tool),
        _ => None,
    }
}

/// The account's agent a request names by template and index: `None`
/// for one named by name, which an account's agent never is.
pub fn connected(agent: &reference::Agent) -> Option<ConnectedAgent> {
    match agent {
        reference::Agent::TemplateIndex { template, index } => Some(ConnectedAgent { template: template.clone(), index: *index }),
        reference::Agent::Name { .. } => None,
    }
}

/// Serve a message that names `account`'s agent: sent to the daemon
/// that holds a connect to the asking tool for that agent, over that
/// connect, and answered with what that daemon answers. The rules:
///
/// 1. **The tool's own container asks.** Any other requester is
///    `Forbidden`. No grant is judged: a tool may ask the agents the
///    connects open on it are held for, and nobody else may.
/// 2. **By template and index.** A name is the request's error.
/// 3. **Over the connect held for that account's agent** on the asking
///    tool's own run — [`Attended`](crate::containers::Attended) — the
///    newest where two are held. None is `NotConnected`: no connect is
///    open for it, or the one open states no agent, or another.
/// 4. **In the order the tool asked.** The request was given its place
///    as it was read, among this tool's requests for this account's
///    agent, and is sent over the connect when its turn comes: so two
///    requests the tool sends one after the other reach the agent's
///    daemon in that order, and are given their places there in it.
///    Neither the turn nor the send outlasts the tool's own request:
///    one the tool let go of is taken out of the order and sent
///    nowhere.
/// 5. **One well-formed answer, whatever the holder sends.** What the
///    holder answers on the channel is read as an answer to a message
///    and passed on as it came, by these rules: an item is passed on
///    for a request that watches, up to and including the one that is
///    its last; any other answer is the one answer, and nothing after
///    it is passed on; what is no answer at all is the error, in its
///    place.
/// 6. **A connect that ends first** — the holder's connection lost, the
///    connect let go, the tool's run over — is the error, unless the
///    answer was whole already. The message may have reached the agent
///    all the same: nothing takes one back.
/// 7. **The tool lets go.** When the tool's request is cancelled or
///    its connection ends with the answer unfinished, the holder is
///    told — a [`MessageCancel`](channel_request::MessageCancel) —
///    and what it still answers is taken and dropped, on a task of its
///    own, to the channel's end. Nothing more is passed on.
/// 8. **The sender is the tool, the receiver the account**, in the
///    events' graph.
pub async fn serve(scope: &ScopeHandle, frame: request::Frame, account: Account, arrival: Option<Arrival>, who: Who, daemon: &Arc<Daemon>) {
    let account = normal(account);
    // Rules 1 and 2. A request these refuse was given no place.
    let Some(tool) = asking_tool(&who) else {
        return reply::reply(scope, &Frame::Forbidden).await;
    };
    let Some(agent) = connected(&frame.agent) else {
        return reply::reply(scope, &Frame::Error(reply::failure(&"an account's agent is named by its template and its index"))).await;
    };
    let Some(mut arrival) = arrival else {
        return reply::reply(scope, &Frame::Error(reply::failure(&"the message could not be given its place in the order"))).await;
    };
    let sender = match sender(daemon, who).await {
        Ok(Some(sender)) => sender,
        Ok(None) => {
            arrival.leave().await;
            return reply::reply(scope, &Frame::Forbidden).await;
        }
        Err(error) => {
            arrival.leave().await;
            return reply::reply(scope, &Frame::Error(error)).await;
        }
    };
    // Rule 3.
    let connect = match daemon.live.tool_run(tool).await {
        Some(run) => run.holds.attended.held_for(&account, &agent).await,
        None => None,
    };
    let Some(connect) = connect else {
        arrival.leave().await;
        return reply::reply(scope, &Frame::NotConnected).await;
    };
    scope.allowed().await;
    let id = uuid::Uuid::new_v4().to_string();
    let watched = frame.watch == Some(true);
    let asked = channel_request::Frame::Message(channel_request::Message { id: id.clone(), agent, message: frame.message, watch: frame.watch });
    let mut payload = Vec::new();
    if let Err(error) = asked.encode(&mut Writer::new(&mut payload)) {
        arrival.leave().await;
        return reply::reply(scope, &Frame::Error(reply::failure(&error))).await;
    }
    // Rule 4.
    let sent = tokio::select! {
        channel = async {
            arrival.turn(None).await;
            connect.send_channel_request(&payload).await
        } => Some(channel),
        _ = scope.over() => None,
    };
    arrival.leave().await;
    let Some(channel) = sent else {
        return;
    };
    // Rule 8.
    events::record(daemon, &sender, &Creator::Client(Client { identity: account.identity, via: account.via })).await;
    carry(scope, &connect, channel, id, watched).await;
}

/// The place a request for `account`'s agent takes as it is read: in
/// the order of the asking tool's requests for that agent — rule 4 of
/// [`serve`]. `None` for one `serve` refuses before it looks for a
/// connect: not a tool's own container, or an agent named by name.
pub async fn arrive(daemon: &Arc<Daemon>, who: &Who, account: Account, agent: &reference::Agent) -> Option<Arrival> {
    let tool = asking_tool(who)?;
    let agent = connected(agent)?;
    Some(daemon.live.arrivals.known(Target::Connected { tool, account: normal(account), agent }).await)
}

/// `account` with an empty `via` taken for none: one account's agent
/// is one agent however its `via` was written.
fn normal(account: Account) -> Account {
    Account { identity: account.identity, via: account.via.filter(|via| !via.0.is_empty()) }
}

/// The asking tool as a sender: its container's standing, read now.
/// `None` for a container that stands no more.
async fn sender(daemon: &Daemon, who: Who) -> Result<Option<Creator>, diverge_sdk::shared::error::Error> {
    let mut conn = daemon.store.acquire().await.map_err(|error| reply::failure(&error))?;
    let standing = Standing::of(&mut conn, who).await.map_err(|error| reply::failure(&error))?;
    Ok(standing.map(|standing| standing.creator.clone()))
}

/// Rules 5 to 7 of [`serve`]: what the holder answers on `channel`,
/// passed on to the tool's `scope` until the answer is whole, the
/// connect ends, or the tool lets go.
async fn carry(scope: &ScopeHandle, connect: &Arc<ScopeHandle>, mut channel: Channel, id: String, watched: bool) {
    // Whether the answer is whole: the one answer was passed on, or a
    // watch's last item was.
    let mut whole = false;
    let mut last = Last::default();
    loop {
        let bytes = tokio::select! {
            bytes = channel.response_receiver.recv() => bytes,
            // Rule 6: a scope this daemon finished itself closes the
            // channel only at the holder's next frame, so its end is
            // heard here.
            _ = connect.over() => None,
            // Rule 7.
            _ = scope.over() => {
                tokio::spawn(let_go(Arc::clone(connect), channel, id));
                return;
            }
        };
        let Some(bytes) = bytes else {
            break;
        };
        let payload = match answer(&bytes) {
            Some(Answer::Frame(payload)) => payload,
            Some(Answer::Finish) => return,
            None => continue,
        };
        // Rule 5.
        if whole {
            continue;
        }
        match Frame::decode(&payload) {
            Ok(Frame::Item(Entry::Agent(item))) if watched => {
                whole = last.is(&item);
                scope.send_response(&payload).await;
            }
            Ok(Frame::Item(_)) | Err(_) => {
                whole = true;
                reply::reply(scope, &Frame::Error(reply::failure(&"what the connect's holder answered is no answer to the message"))).await;
            }
            Ok(_) => {
                whole = true;
                scope.send_response(&payload).await;
            }
        }
    }
    // Rule 6.
    if !whole {
        reply::reply(scope, &Frame::Error(reply::failure(&"the connect to the agent's daemon ended before the message's outcome was known"))).await;
    }
}

/// Rule 7 of [`serve`]: the holder told the message's answer is wanted
/// no more, and both channels taken to their ends with nothing kept.
async fn let_go(connect: Arc<ScopeHandle>, channel: Channel, id: String) {
    let mut payload = Vec::new();
    if channel_request::Frame::MessageCancel(channel_request::MessageCancel { id }).encode(&mut Writer::new(&mut payload)).is_err() {
        return channel.discard().await;
    }
    let cancel = connect.send_channel_request(&payload).await;
    tokio::join!(cancel.discard(), channel.discard());
}
