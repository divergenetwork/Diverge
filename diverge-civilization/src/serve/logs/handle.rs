//! The `logs` endpoint: whose log, judged, then sent.

use std::sync::Arc;

use diverge_sdk::civilization::agent_log;
use diverge_sdk::civilization::command_log;
use diverge_sdk::civilization::endpoints::logs::client::channel_request;
use diverge_sdk::civilization::endpoints::logs::client::request::{self, Subject};
use diverge_sdk::civilization::endpoints::logs::server::response::{Entry, Frame};
use diverge_sdk::civilization::grant;
use diverge_sdk::civilization::tool_log;
use diverge_sdk::wire::decode::Decode as _;
use diverge_sdk::wire::server::scope_handle::ScopeHandle;

use super::{Failure, Span, send};
use crate::commands::{AdminKey, Commander};
use crate::containers::lifecycle::RunLog;
use crate::civilization::{Civilization, Log};
use crate::judge::{self, Standing, Who};
use crate::serve::{agents, reply, tools};
use crate::store;

/// Send what the filter yields, watch if asked, and finish the scope.
pub async fn handle(scope: ScopeHandle, frame: request::Frame, who: Who, civilization: &Civilization) {
    if let Err(error) = serve(&scope, frame, who, civilization).await {
        reply::reply(&scope, &Frame::Error(reply::failure(&error))).await;
    }
    scope.send_response_finish().await;
}

/// Judge the subject by its own family's `logs` grant and send its log.
///
/// The rules:
///
/// 1. No standing, no `logs` grant over the subject's family at all, or
///    a subject the grants do not reach, is `Forbidden`.
/// 2. A subject that is not there is the scope's error.
/// 3. Else the log is sent, and watched if asked, as
///    [`logs`](crate::serve::logs) states, each item wrapped in the
///    subject's kind; the scope is marked let through first, since a
///    watch's first answer may be long in coming.
/// 4. An administrator's command log is read by administrators alone.
async fn serve(scope: &ScopeHandle, frame: request::Frame, who: Who, civilization: &Civilization) -> Result<(), Failure> {
    let mut conn = civilization.store.acquire().await?;
    let Some(standing) = Standing::of(&mut conn, who).await? else {
        reply::reply(scope, &Frame::Forbidden).await;
        return Ok(());
    };
    let span = Span {
        from: frame.logs_index_from,
        to: frame.logs_index_to,
        created_from: frame.created_from,
        created_to: frame.created_to,
        last: frame.last,
        count: frame.count,
        watch: frame.watch,
    };
    let (types, from, to) = (&frame.types, frame.created_from, frame.created_to);
    match &frame.of {
        Subject::Agent(reference) => {
            if !judge::agents::holds(&standing, grant::agents::Over::Logs) {
                reply::reply(scope, &Frame::Forbidden).await;
                return Ok(());
            }
            let Some(agent) = store::agents::by_reference(&mut conn, reference, false).await? else {
                reply::reply(scope, &Frame::Error(reply::failure(&"the agent named is none the civilization has"))).await;
                return Ok(());
            };
            drop(conn);
            if !judge::agents::over(&standing, grant::agents::Over::Logs, &agent, agents::state(civilization, agent.id).await) {
                reply::reply(scope, &Frame::Forbidden).await;
                return Ok(());
            }
            scope.allowed().await;
            // Subscribe before the first read; the handle itself is let
            // go, so the agent's deletion — the sender gone — ends the
            // watch.
            let (rewrites, latest) = held(civilization.live.log(&civilization.store, agent.id).await);
            let keep = |item: &agent_log::ItemWrapper| crate::logs::matches(types, from, to, agent_log::ItemType::of(&item.item).name(), item.created);
            send(scope, civilization, agent.id, &rewrites, latest, &span, keep, |item| Frame::Item(Entry::Agent(item)), Frame::Watch, is_cancel).await?;
        }
        Subject::Tool(reference) => {
            if !judge::tools::holds(&standing, grant::tools::Over::Logs) {
                reply::reply(scope, &Frame::Forbidden).await;
                return Ok(());
            }
            // Another civilization's tool, which an agent here lists, has a
            // log here too: what this civilization routed into it.
            let key = if let diverge_sdk::civilization::reference::Owner::Civilization(place) = &reference.owner {
                let Some(tool) = store::tools::remote_by_place(&mut conn, &reference.template, place).await? else {
                    reply::reply(scope, &Frame::Error(reply::failure(&"the tool named is none the civilization has"))).await;
                    return Ok(());
                };
                let loaded = tools::load_remote(&mut conn, civilization, &tool).await?;
                if !judge::tools::over(&standing, grant::tools::Over::Logs, &loaded.facts(&tool)) {
                    reply::reply(scope, &Frame::Forbidden).await;
                    return Ok(());
                }
                tool.id
            } else {
                let Some((tool, _)) = tools::resolve(&mut conn, civilization, reference, false).await? else {
                    reply::reply(scope, &Frame::Error(reply::failure(&"the tool named is none the civilization has"))).await;
                    return Ok(());
                };
                let Some(loaded) = tools::load(&mut conn, civilization, &tool).await? else {
                    reply::reply(scope, &Frame::Error(reply::failure(&"the tool named is none the civilization has"))).await;
                    return Ok(());
                };
                if !judge::tools::over(&standing, grant::tools::Over::Logs, &loaded.facts(&tool)) {
                    reply::reply(scope, &Frame::Forbidden).await;
                    return Ok(());
                }
                tool.id
            };
            drop(conn);
            scope.allowed().await;
            let (rewrites, latest) = held(civilization.live.tool_log(&civilization.store, key).await);
            let keep = |item: &tool_log::ItemWrapper| crate::logs::matches(types, from, to, tool_log::ItemType::of(&item.item).name(), item.created);
            send(scope, civilization, key, &rewrites, latest, &span, keep, |item| Frame::Item(Entry::Tool(item)), Frame::Watch, is_cancel).await?;
        }
        Subject::Account(identity) => {
            if !judge::accounts::holds(&standing, grant::accounts::Over::Logs) {
                reply::reply(scope, &Frame::Forbidden).await;
                return Ok(());
            }
            let Some(account) = store::accounts::by_identity(&mut conn, identity, false).await? else {
                // An administrator is an account that is not stored:
                // its log is read as an account's, judged as one, and
                // kept by its identity.
                if !civilization.authenticator.is_admin(identity) {
                    reply::reply(scope, &Frame::Error(reply::failure(&"the account named is none the civilization has"))).await;
                    return Ok(());
                }
                let tags = store::admins::tags(&mut conn, identity, false).await?;
                drop(conn);
                let connected = civilization.live.admins_connected().await.contains(identity);
                if !judge::accounts::over_admin(&standing, grant::accounts::Over::Logs, identity, &tags, connected) {
                    reply::reply(scope, &Frame::Forbidden).await;
                    return Ok(());
                }
                let key = match store::hash::identity_key(identity) {
                    Ok(key) => AdminKey(key),
                    Err(error) => {
                        reply::reply(scope, &Frame::Error(reply::failure(&error))).await;
                        return Ok(());
                    }
                };
                scope.allowed().await;
                let commander = Commander::Admin(key);
                let log = civilization.live.command_log(commander).await;
                let (rewrites, latest) = (log.rewrites.clone(), log.latest.subscribe());
                drop(log);
                let keep = |item: &command_log::ItemWrapper| crate::logs::matches(types, from, to, command_log::ItemType::of(&item.item).name(), item.created);
                let sent = send(scope, civilization, key, &rewrites, latest, &span, keep, |item| Frame::Item(Entry::Account(item)), Frame::Watch, is_cancel).await;
                civilization.live.release_command_log(commander).await;
                sent?;
                return Ok(());
            };
            drop(conn);
            let connected = civilization.live.is_connected(account.id).await;
            if !judge::accounts::over(&standing, grant::accounts::Over::Logs, &account, connected) {
                reply::reply(scope, &Frame::Forbidden).await;
                return Ok(());
            }
            scope.allowed().await;
            // The handle let go at once, so the account's deletion ends
            // the watch; the entry let go once the watch is over.
            let commander = Commander::Account(account.id);
            let log = civilization.live.command_log(commander).await;
            let (rewrites, latest) = (log.rewrites.clone(), log.latest.subscribe());
            drop(log);
            let keep = |item: &command_log::ItemWrapper| crate::logs::matches(types, from, to, command_log::ItemType::of(&item.item).name(), item.created);
            let sent = send(scope, civilization, account.id, &rewrites, latest, &span, keep, |item| Frame::Item(Entry::Account(item)), Frame::Watch, is_cancel).await;
            civilization.live.release_command_log(commander).await;
            sent?;
        }
        Subject::Admin(identity) => {
            // Rule 4: an administrator's log is read by administrators
            // alone; an identity the civilization has kept nothing for reads
            // empty.
            if !standing.admin() {
                reply::reply(scope, &Frame::Forbidden).await;
                return Ok(());
            }
            drop(conn);
            let key = match store::hash::identity_key(identity) {
                Ok(key) => AdminKey(key),
                Err(error) => {
                    reply::reply(scope, &Frame::Error(reply::failure(&error))).await;
                    return Ok(());
                }
            };
            scope.allowed().await;
            // Rule 1 of `command_log`: only a configured administrator's
            // log is kept live; any other identity's watch holds a log of
            // its own, which nothing appends to, for its length.
            let commander = Commander::Admin(key);
            let own = (!civilization.authenticator.is_admin(identity)).then(Log::new);
            let (rewrites, latest) = match &own {
                Some(own) => (own.rewrites.clone(), own.latest.subscribe()),
                None => {
                    let log = civilization.live.command_log(commander).await;
                    (log.rewrites.clone(), log.latest.subscribe())
                }
            };
            let keep = |item: &command_log::ItemWrapper| crate::logs::matches(types, from, to, command_log::ItemType::of(&item.item).name(), item.created);
            let sent = send(scope, civilization, key, &rewrites, latest, &span, keep, |item| Frame::Item(Entry::Admin(item)), Frame::Watch, is_cancel).await;
            if own.is_none() {
                civilization.live.release_command_log(commander).await;
            }
            sent?;
        }
    }
    Ok(())
}

/// What a read of a run's log holds of its live log: the lock every
/// read shares, and a watch of its latest index. The live log itself
/// is let go, so the record's deletion — the sender gone — ends the
/// watch.
fn held(log: Arc<RunLog>) -> (crate::logs::Rewrites, tokio::sync::watch::Receiver<u64>) {
    (log.rewrites.clone(), log.latest.subscribe())
}

/// Whether a channel request's payload is the cancel.
fn is_cancel(payload: &[u8]) -> bool {
    matches!(channel_request::Frame::decode(payload), Ok(channel_request::Frame::Cancel))
}
