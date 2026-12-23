//! Holding an agent for an account, or renewing one held.

use std::sync::Arc;

use diverge_sdk::civilization::endpoints::accounts::agents::create::client::request;
use diverge_sdk::civilization::endpoints::accounts::agents::create::server::response::Frame;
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

/// The record made, its lease seven days from now, or renewed where it
/// is held already: `Exists` with the new end.
async fn serve(frame: request::Frame, who: Who, civilization: &Arc<Civilization>) -> Result<Frame, store::Error> {
    let mut tx = civilization.store.begin().await?;
    let Some(standing) = Standing::of(&mut tx, who).await? else {
        return Ok(Frame::Forbidden);
    };
    let holder = match super::holder(&mut tx, civilization, &standing, frame.account.as_ref(), Over::AgentsCreate).await? {
        Holder::Found(holder) => holder,
        Holder::NotFound => return Ok(Frame::NotFound),
        Holder::Forbidden => return Ok(Frame::Forbidden),
    };
    let (expires, made) = accounts_agents::create(&mut tx, &holder, &frame.agent, &standing.creator).await?;
    tx.commit().await?;
    civilization.live.changed(Kind::AccountsAgents);
    let lease = Lease { expires };
    Ok(if made { Frame::Created(lease) } else { Frame::Exists(lease) })
}
