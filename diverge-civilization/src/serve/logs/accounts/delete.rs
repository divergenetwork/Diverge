//! Deleting accounts' logs, from the oldest entry on.

use std::sync::Arc;

use chrono::{DateTime, Utc};
use diverge_sdk::civilization::endpoints::accounts::Reference;
use diverge_sdk::civilization::endpoints::logs::accounts::delete::client::request;
use diverge_sdk::civilization::endpoints::logs::accounts::delete::server::response::Frame;
use diverge_sdk::wire::server::scope_handle::ScopeHandle;

use crate::civilization::Civilization;
use crate::logs::{self, Limits};
use crate::serve::logs::Failure;
use crate::serve::reply;
use crate::store::{self, accounts};

/// Answer the delete and finish the scope. `before` is when the request
/// was let through, taken before it was logged.
pub async fn handle(scope: ScopeHandle, frame: request::Frame, before: DateTime<Utc>, civilization: &Arc<Civilization>) {
    let answer = match serve(frame, before, civilization).await {
        Ok(answer) => answer,
        Err(error) => Frame::Error(reply::failure(&error)),
    };
    reply::reply(&scope, &answer).await;
    scope.send_response_finish().await;
}

/// Delete the oldest entries of the accounts' logs. The rules:
///
/// 1. The error where no account is named; one named twice is one.
/// 2. **Every one is there, or nothing goes**: `NotFound` names each that
///    is none.
/// 3. **One transaction**, on the records' own connection, whose commit
///    waits for the disk: once answered, what went is gone, and the
///    numbers that went are kept, whatever ends the civilization or its
///    database's host.
/// 4. **What was kept from `before` on stays**, the request's own entry
///    among it: see [`logs::delete`].
/// 5. **An account deleted meanwhile** takes its log with it, and is no
///    failure.
///
/// Nobody watching a log is told: a watch sends what is appended.
async fn serve(frame: request::Frame, before: DateTime<Utc>, civilization: &Civilization) -> Result<Frame, Failure> {
    // Rule 1.
    if frame.accounts.is_empty() {
        return Ok(Frame::Error(reply::failure(&"no account is named")));
    }
    let mut named: Vec<Reference> = Vec::with_capacity(frame.accounts.len());
    for account in frame.accounts {
        if !named.contains(&account) {
            named.push(account);
        }
    }
    // Rule 3.
    let mut tx = civilization.store.begin().await?;
    // Rule 2.
    let mut books = Vec::with_capacity(named.len());
    let mut none = Vec::new();
    for account in named {
        match accounts::by_identity(&mut tx, &account, false).await? {
            Some(account) => books.push(account.id),
            None => none.push(account),
        }
    }
    if !none.is_empty() {
        return Ok(Frame::NotFound { accounts: none });
    }
    let limits = Limits { logs_index_to: frame.logs_index_to, created_to: frame.created_to, before };
    let count = logs::delete(&mut tx, &books, limits).await?;
    tx.commit().await.map_err(store::Error::from)?;
    Ok(Frame::Deleted { count })
}
