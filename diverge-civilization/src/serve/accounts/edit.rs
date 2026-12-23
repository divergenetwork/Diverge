//! Editing an account: a patch to its description and its roles.

use diverge_sdk::civilization::endpoints::accounts::edit::client::request::{self, Editable};
use diverge_sdk::civilization::endpoints::accounts::edit::server::response::Frame;
use diverge_sdk::civilization::grant::accounts::Over;
use diverge_sdk::wire::server::scope_handle::ScopeHandle;

use super::{NamedRoles, named_roles};
use crate::civilization::{Connected, Civilization, Kind};
use crate::judge::{self, Standing, Who};
use crate::serve::inner;
use crate::serve::reply;
use crate::store::{self, accounts};

/// Answer the edit and finish the scope.
pub async fn handle(scope: ScopeHandle, frame: request::Frame, who: Who, civilization: &Civilization) {
    let answer = match serve(frame, who, civilization).await {
        Ok(answer) => answer,
        Err(error) => Frame::Error(reply::failure(&error)),
    };
    reply::reply(&scope, &answer).await;
    scope.send_response_finish().await;
}

/// `Forbidden` with no `edit` grant at all; `NotFound`; `Forbidden`
/// for an account the grants do not reach, or a role named the caller
/// holds no `grant` over; the `patch` error for a patch that could
/// not be applied or a result that is not an account's editable
/// members; `NoRole`; else the account as the result states, whole or
/// not at all. The identity is not editable — an account is its
/// identity — and every connection a client holds as the account is
/// closed by an edit, so it connects again as the account now stands.
async fn serve(frame: request::Frame, who: Who, civilization: &Civilization) -> Result<Frame, store::Error> {
    let mut tx = civilization.store.begin().await?;
    let Some(standing) = Standing::of(&mut tx, who).await? else {
        return Ok(Frame::Forbidden);
    };
    if !judge::accounts::holds(&standing, Over::Edit) {
        return Ok(Frame::Forbidden);
    }
    let Some(account) = accounts::by_identity(&mut tx, &frame.account, true).await? else {
        // An administrator is an account that is not stored: it is
        // there, judged as an account is, and not edited.
        if civilization.authenticator.is_admin(&frame.account) {
            let tags = store::admins::tags(&mut tx, &frame.account, false).await?;
            let connected = civilization.live.admins_connected().await.contains(&frame.account);
            return Ok(match judge::accounts::over_admin(&standing, Over::Edit, &frame.account, &tags, connected) {
                true => Frame::Administrator,
                false => Frame::Forbidden,
            });
        }
        return Ok(Frame::NotFound);
    };
    let connected = civilization.live.is_connected(account.id).await;
    if !judge::accounts::over(&standing, Over::Edit, &account, connected) {
        return Ok(Frame::Forbidden);
    }
    let current = Editable {
        description: account.description.clone(),
        roles: account.roles.clone(),
    };
    let result = match inner::patched(&current, &frame.patch) {
        Ok(result) => result,
        Err(what) => return Ok(Frame::Error(reply::patch(&what))),
    };
    let roles = if result.roles != current.roles {
        match named_roles(&mut tx, &standing, &result.roles).await? {
            NamedRoles::Roles(roles) => Some(roles),
            NamedRoles::NoRole => return Ok(Frame::NoRole),
            NamedRoles::Forbidden => return Ok(Frame::Forbidden),
        }
    } else {
        None
    };
    accounts::update(&mut tx, account.id, &accounts::Columns { description: result.description }).await?;
    if let Some(roles) = roles {
        accounts::set_roles(&mut tx, account.id, &roles).await?;
    }
    tx.commit().await?;
    civilization.live.disconnect(&Connected::Account(account.id)).await;
    civilization.live.changed(Kind::Accounts);
    civilization.live.changed(Kind::Roles);
    Ok(Frame::Edited)
}
