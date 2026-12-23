//! Renewing an agent an account holds.

use std::sync::Arc;

use diverge_sdk::civilization::endpoints::accounts::agents::renew::client::request;
use diverge_sdk::civilization::endpoints::accounts::agents::renew::server::response::Frame;
use diverge_sdk::civilization::grant::accounts::Over;
use diverge_sdk::wire::server::scope_handle::ScopeHandle;

use super::Holder;
use diverge_sdk::civilization::endpoints::accounts::agents::Lease;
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

/// The record's lease set to end seven days from now.
async fn serve(frame: request::Frame, who: Who, civilization: &Arc<Civilization>) -> Result<Frame, store::Error> {
    let mut tx = civilization.store.begin().await?;
    let Some(standing) = Standing::of(&mut tx, who).await? else {
        return Ok(Frame::Forbidden);
    };
    let holder = match super::holder(&mut tx, civilization, &standing, frame.account.as_ref(), Over::AgentsRenew).await? {
        Holder::Found(holder) => holder,
        Holder::NotFound => return Ok(Frame::NotFound),
        Holder::Forbidden => return Ok(Frame::Forbidden),
    };
    let Some(held) = accounts_agents::find(&mut tx, &holder, &frame.agent, true).await? else {
        return Ok(Frame::NotFound);
    };
    let expires = accounts_agents::renew(&mut tx, held.id).await?;
    tx.commit().await?;
    civilization.live.changed(Kind::AccountsAgents);
    Ok(Frame::Renewed(Lease { expires }))
}
