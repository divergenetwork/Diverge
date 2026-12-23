//! Untagging an account.

use diverge_sdk::civilization::endpoints::accounts::untag::client::request;
use diverge_sdk::civilization::endpoints::accounts::untag::server::response::Frame;
use diverge_sdk::civilization::grant::Tagging;
use diverge_sdk::wire::server::scope_handle::ScopeHandle;

use crate::civilization::{Civilization, Kind};
use crate::judge::{self, Standing, Who};
use crate::serve::reply;
use crate::store::{self, accounts, tags};

/// Answer the untag and finish the scope.
pub async fn handle(scope: ScopeHandle, frame: request::Frame, who: Who, civilization: &Civilization) {
    let answer = match serve(frame, who, civilization).await {
        Ok(answer) => answer,
        Err(error) => Frame::Error(reply::failure(&error)),
    };
    reply::reply(&scope, &answer).await;
    scope.send_response_finish().await;
}

/// `Forbidden` with no `untag` grant at all; `NotFound`; `Forbidden`
/// for an account the grants do not reach, or a tag the grant does
/// not cover; else the tags off the account, a tag not held nothing
/// to take, and an empty list changing nothing.
async fn serve(frame: request::Frame, who: Who, civilization: &Civilization) -> Result<Frame, store::Error> {
    let mut tx = civilization.store.begin().await?;
    let Some(standing) = Standing::of(&mut tx, who).await? else {
        return Ok(Frame::Forbidden);
    };
    if !judge::accounts::holds_tagging(&standing, Tagging::Untag) {
        return Ok(Frame::Forbidden);
    }
    let Some(account) = accounts::by_identity(&mut tx, &frame.account, true).await? else {
        // An administrator is an account that is not stored: its tags
        // are kept by its identity, and changed as an account's are.
        if civilization.authenticator.is_admin(&frame.account) {
            let now = store::admins::tags(&mut tx, &frame.account, true).await?;
            let connected = civilization.live.admins_connected().await.contains(&frame.account);
            if !judge::accounts::tagging_admin(&standing, Tagging::Untag, &frame.account, &now, connected, &frame.tags) {
                return Ok(Frame::Forbidden);
            }
            store::admins::set_tags(&mut tx, &frame.account, &tags::without(&now, &frame.tags)).await?;
            tx.commit().await?;
            civilization.live.changed(Kind::Accounts);
            return Ok(Frame::Untagged);
        }
        return Ok(Frame::NotFound);
    };
    let connected = civilization.live.is_connected(account.id).await;
    if !judge::accounts::tagging(&standing, Tagging::Untag, &account, connected, &frame.tags) {
        return Ok(Frame::Forbidden);
    }
    accounts::set_tags(&mut tx, account.id, &tags::without(&account.tags, &frame.tags)).await?;
    tx.commit().await?;
    civilization.live.changed(Kind::Accounts);
    Ok(Frame::Untagged)
}
