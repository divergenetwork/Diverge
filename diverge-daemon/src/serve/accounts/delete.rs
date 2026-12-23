//! Deleting an account.

use std::sync::Arc;

use diverge_sdk::daemon::endpoints::accounts::delete::client::request;
use diverge_sdk::daemon::endpoints::accounts::delete::server::response::Frame;
use diverge_sdk::daemon::grant::accounts::Over;
use diverge_sdk::wire::server::scope_handle::ScopeHandle;

use crate::commands::Commander;
use crate::logs;
use crate::daemon::{Connected, Daemon, Kind};
use crate::judge::{self, Standing, Who};
use crate::serve::reply;
use crate::containers;
use crate::store::{self, accounts, accounts_agents};

/// Answer the delete and finish the scope.
pub async fn handle(scope: ScopeHandle, frame: request::Frame, who: Who, daemon: &Arc<Daemon>) {
    let answer = match serve(frame, who, daemon).await {
        Ok(answer) => answer,
        Err(error) => Frame::Error(reply::failure(&error)),
    };
    reply::reply(&scope, &answer).await;
    scope.send_response_finish().await;
}

/// `Forbidden` with no `delete` grant at all; `NotFound`; `Forbidden`
/// for an account the grants do not reach; else the account gone, its
/// holdings of roles with it, the agents it holds with it — every
/// connect for them ended and their tools looked at — what it created
/// keeping its creator, and every connection a client had as it
/// closed.
async fn serve(frame: request::Frame, who: Who, daemon: &Arc<Daemon>) -> Result<Frame, store::Error> {
    let mut tx = daemon.store.begin().await?;
    let Some(standing) = Standing::of(&mut tx, who).await? else {
        return Ok(Frame::Forbidden);
    };
    if !judge::accounts::holds(&standing, Over::Delete) {
        return Ok(Frame::Forbidden);
    }
    let Some(account) = accounts::by_identity(&mut tx, &frame.account, true).await? else {
        // An administrator is an account that is not stored: it is
        // there, judged as an account is, and not deleteed.
        if daemon.authenticator.is_admin(&frame.account) {
            let tags = store::admins::tags(&mut tx, &frame.account, false).await?;
            let connected = daemon.live.admins_connected().await.contains(&frame.account);
            return Ok(match judge::accounts::over_admin(&standing, Over::Delete, &frame.account, &tags, connected) {
                true => Frame::Administrator,
                false => Frame::Forbidden,
            });
        }
        return Ok(Frame::NotFound);
    };
    let connected = daemon.live.is_connected(account.id).await;
    if !judge::accounts::over(&standing, Over::Delete, &account, connected) {
        return Ok(Frame::Forbidden);
    }
    // The agents it holds, under the lock of every one of their tools'
    // templates.
    let held = accounts_agents::of_holder(&mut tx, &account.identity).await?;
    let mut templates: Vec<String> = held.iter().flat_map(|one| one.tools.iter().map(|(_, template)| template.clone())).collect();
    templates.sort();
    templates.dedup();
    store::tools::lock_all(&mut tx, &templates).await?;
    for one in &held {
        accounts_agents::delete(&mut tx, one.id).await?;
    }
    accounts::delete(&mut tx, account.id).await?;
    tx.commit().await?;
    for one in &held {
        let tools: Vec<_> = one.tools.iter().map(|(tool, _)| *tool).collect();
        crate::serve::accounts::agents::end(daemon, &one.holder, &one.agent, &tools).await;
    }
    if !held.is_empty() {
        containers::reap_now(daemon, &templates).await;
        daemon.live.changed(Kind::AccountsAgents);
        daemon.live.changed(Kind::Tools);
    }
    daemon.live.disconnect(&Connected::Account(account.id)).await;
    // Its command log goes with it; a log that cannot be removed is
    // left where it lies, the account gone either way.
    daemon.live.end_command_log(Commander::Account(account.id)).await;
    let _ = logs::remove(&daemon.logs, account.id).await;
    daemon.live.changed(Kind::Accounts);
    daemon.live.changed(Kind::Roles);
    Ok(Frame::Deleted)
}
