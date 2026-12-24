//! Deleting an account.

use std::sync::Arc;

use diverge_sdk::civilization::endpoints::accounts::delete::client::request;
use diverge_sdk::civilization::endpoints::accounts::delete::server::response::Frame;
use diverge_sdk::civilization::grant::accounts::Over;
use diverge_sdk::wire::server::scope_handle::ScopeHandle;

use crate::commands::Commander;
use crate::logs;
use crate::civilization::{Connected, Civilization, Kind};
use crate::judge::{self, Standing, Who};
use crate::serve::reply;
use crate::store::{self, accounts};

/// Answer the delete and finish the scope.
pub async fn handle(scope: ScopeHandle, frame: request::Frame, who: Who, civilization: &Arc<Civilization>) {
    let answer = match serve(frame, who, civilization).await {
        Ok(answer) => answer,
        Err(error) => Frame::Error(reply::failure(&error)),
    };
    reply::reply(&scope, &answer).await;
    scope.send_response_finish().await;
}

/// `Forbidden` with no `delete` grant at all; `NotFound`; `Forbidden`
/// for an account the grants do not reach; else the account gone, its
/// holdings of roles with it, what it created keeping its creator, and
/// every connection a client had as it closed.
async fn serve(frame: request::Frame, who: Who, civilization: &Arc<Civilization>) -> Result<Frame, store::Error> {
    let mut tx = civilization.store.begin().await?;
    let Some(standing) = Standing::of(&mut tx, who).await? else {
        return Ok(Frame::Forbidden);
    };
    if !judge::accounts::holds(&standing, Over::Delete) {
        return Ok(Frame::Forbidden);
    }
    let Some(account) = accounts::by_identity(&mut tx, &frame.account, true).await? else {
        // An administrator is an account that is not stored: it is
        // there, judged as an account is, and not deleteed.
        if civilization.authenticator.is_admin(&frame.account) {
            let tags = store::admins::tags(&mut tx, &frame.account, false).await?;
            let connected = civilization.live.admins_connected().await.contains(&frame.account);
            return Ok(match judge::accounts::over_admin(&standing, Over::Delete, &frame.account, &tags, connected) {
                true => Frame::Administrator,
                false => Frame::Forbidden,
            });
        }
        return Ok(Frame::NotFound);
    };
    let connected = civilization.live.is_connected(account.id).await;
    if !judge::accounts::over(&standing, Over::Delete, &account, connected) {
        return Ok(Frame::Forbidden);
    }
    accounts::delete(&mut tx, account.id).await?;
    tx.commit().await?;
    civilization.live.disconnect(&Connected::Account(account.id)).await;
    // Its command log goes with it; a log that cannot be removed is
    // left where it lies, the account gone either way.
    civilization.live.end_command_log(Commander::Account(account.id)).await;
    let _ = logs::remove(&civilization.logs, account.id).await;
    civilization.live.changed(Kind::Accounts);
    civilization.live.changed(Kind::Roles);
    Ok(Frame::Deleted)
}
