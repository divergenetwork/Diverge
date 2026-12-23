//! Forgetting this civilization's record of an agent held on another civilization.

use std::sync::Arc;

use diverge_sdk::civilization::endpoints::agents::delete_external::client::request;
use diverge_sdk::civilization::endpoints::agents::delete_external::server::response::Frame;
use diverge_sdk::civilization::grant::agents::Over;
use diverge_sdk::civilization::reference;
use diverge_sdk::wire::server::scope_handle::ScopeHandle;

use super::{Failure, state};
use crate::civilization::{Civilization, Kind};
use crate::externals::{self, Pair};
use crate::judge::{self, Standing, Who};
use crate::serve::reply;
use crate::store::{agents, agents_external};

/// Serve the request and finish the scope: one answer.
pub async fn handle(scope: ScopeHandle, frame: request::Frame, who: Who, civilization: &Arc<Civilization>) {
    let answer = match serve(frame, who, civilization).await {
        Ok(answer) => answer,
        Err(error) => Frame::Error(reply::failure(&error)),
    };
    reply::reply(&scope, &answer).await;
    scope.send_response_finish().await;
}

/// The record deleted, and the other civilization asked once, without
/// waiting, to delete the agent there. The rules:
///
/// 1. **The agent's `delete_external`.** Judged over the agent as it
///    is; over one deleted, by its template and its index alone — see
///    [`over_deleted`](judge::agents::over_deleted).
/// 2. **Only a record nothing wants.** One of a civilization and route the
///    agent still lists a tool of is `Listed`: the sync would make it
///    again at once.
/// 3. **One last attempt there**, after the record is gone: see
///    [`externals::forget`].
async fn serve(frame: request::Frame, who: Who, civilization: &Arc<Civilization>) -> Result<Frame, Failure> {
    let mut conn = civilization.store.acquire().await?;
    let Some(standing) = Standing::of(&mut conn, who).await? else {
        return Ok(Frame::Forbidden);
    };
    if !judge::agents::holds(&standing, Over::DeleteExternal) {
        return Ok(Frame::Forbidden);
    }
    // Rule 1.
    let (template, index) = match agents::by_reference(&mut conn, &frame.agent, false).await? {
        Some(agent) => {
            if !judge::agents::over(&standing, Over::DeleteExternal, &agent, state(civilization, agent.id).await) {
                return Ok(Frame::Forbidden);
            }
            (agent.template.clone(), agent.index)
        }
        None => {
            let reference::Agent::TemplateIndex { template, index } = &frame.agent else {
                return Ok(Frame::NotFound);
            };
            if agents_external::of_agent(&mut conn, template, *index).await?.is_empty() {
                return Ok(Frame::NotFound);
            }
            if !judge::agents::over_deleted(&standing, Over::DeleteExternal, template, *index) {
                return Ok(Frame::Forbidden);
            }
            (template.clone(), *index)
        }
    };
    let pair = Pair { template, index, remote: frame.remote };
    // Rule 2.
    if !agents_external::desired(&mut conn, &pair).await?.is_empty() {
        return Ok(Frame::Listed);
    }
    if !agents_external::delete(&mut conn, &pair).await? {
        return Ok(Frame::NotFound);
    }
    drop(conn);
    civilization.live.changed(Kind::Agents);
    civilization.live.changed(Kind::Civilizations);
    // Rule 3.
    externals::forget(civilization, pair);
    Ok(Frame::Deleted)
}
