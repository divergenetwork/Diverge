//! Taking tags off an agent an account holds.

use std::sync::Arc;

use diverge_sdk::civilization::endpoints::accounts::agents::untag::client::request;
use diverge_sdk::civilization::endpoints::accounts::agents::untag::server::response::Frame;
use diverge_sdk::civilization::grant::accounts::Over;
use diverge_sdk::wire::server::scope_handle::ScopeHandle;

use super::Holder;
use crate::store::tags;
use crate::civilization::{Civilization, Kind};
use crate::judge::{Standing, Who};
use crate::serve::reply;
use crate::store::{self, accounts_agents};

/// Serve the request and finish the scope: one answer.
pub async fn handle(scope: ScopeHandle, frame: request::Frame, who: Who, civilization: &Arc<Civilization>) {
    let answer = match serve(frame, who, civilization).await {
        Ok(answer) => answer,
        Err(error) => Frame::Error(reply::failure(&error)),
    };
    reply::reply(&scope, &answer).await;
    scope.send_response_finish().await;
}

/// The record's tags changed: a tag held already, or not held, is no
/// failure.
async fn serve(frame: request::Frame, who: Who, civilization: &Arc<Civilization>) -> Result<Frame, store::Error> {
    let mut tx = civilization.store.begin().await?;
    let Some(standing) = Standing::of(&mut tx, who).await? else {
        return Ok(Frame::Forbidden);
    };
    let holder = match super::holder(&mut tx, civilization, &standing, frame.account.as_ref(), Over::AgentsUntag).await? {
        Holder::Found(holder) => holder,
        Holder::NotFound => return Ok(Frame::NotFound),
        Holder::Forbidden => return Ok(Frame::Forbidden),
    };
    let Some(held) = accounts_agents::find(&mut tx, &holder, &frame.agent, true).await? else {
        return Ok(Frame::NotFound);
    };
    accounts_agents::set_tags(&mut tx, held.id, &tags::without(&held.tags, &frame.tags)).await?;
    tx.commit().await?;
    civilization.live.changed(Kind::AccountsAgents);
    Ok(Frame::Untagged)
}
