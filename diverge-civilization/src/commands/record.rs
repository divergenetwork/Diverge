//! Keeping one request in its requester's book.

use std::sync::Arc;

use diverge_sdk::civilization::agent_log;
use diverge_sdk::civilization::command_log::{self, Command};
use diverge_sdk::civilization::tool_log;

use super::{Commander, body};
use crate::authorizers::{Asked, Decision};
use crate::containers::lifecycle;
use crate::containers::tool_log as tool_logs;
use crate::civilization::Civilization;
use crate::judge::Who;
use crate::logs;
use crate::serve::reply;
use crate::store::AccountId;

/// Have the request kept, once its authorizer has been asked. The rules:
///
/// 1. **What came of asking is kept with it**: the authorizer, whether
///    it authorized the request, what it said with a refusal, and why it gave no answer where it gave
///    none, which its requester having left first is one of.
/// 2. **A request nothing was asked about is not kept**: its requester
///    is on record no more, or could not be read.
/// 3. **Its secrets are not**: see [`body`]. The authorizer was given
///    them.
/// 4. **Into the requester's book** ([`Commander`]), on a task of its
///    own, so that the request never waits on the log.
pub fn record(path: &str, payload: &[u8], who: &Who, asked: &Asked, civilization: &Arc<Civilization>) {
    // Rule 2.
    let Some(authorizer) = asked.authorizer.clone() else {
        return;
    };
    let command = Command {
        path: path.to_string(),
        // Rule 3.
        request: body(path, payload),
        // Rule 1.
        authorizer,
        authorized: asked.decision == Decision::Authorized,
        authorizer_error: match &asked.decision {
            Decision::Failed(error) => Some(error.clone()),
            Decision::Left => Some(reply::failure(&"the caller left before the authorizer answered")),
            Decision::Authorized | Decision::Unauthorized(_) => None,
        },
        authorizer_message: match &asked.decision {
            Decision::Unauthorized(message) => message.clone(),
            Decision::Authorized | Decision::Failed(_) | Decision::Left => None,
        },
    };
    // Rule 4.
    let (commander, civilization) = (Commander::of(who), Arc::clone(civilization));
    tokio::spawn(async move { keep(&civilization, commander, command).await });
}

/// The command into its book, under the book's live lock, which is let
/// go after, as rule 2 of [`command_log`](crate::civilization::Live::command_log)
/// states. A container's goes into its own log, a tool's or an
/// agent's, as any item that moves nothing in the run's life does. A
/// log that cannot be written fails nothing it records.
async fn keep(civilization: &Civilization, commander: Commander, command: Command) {
    match commander {
        Commander::Account(id) => {
            {
                let log = civilization.live.command_log(commander).await;
                let _held = log.lock.lock().await;
                if let Ok(index) = append(civilization, id, command_log::Item::Command(command)).await {
                    log.latest.send_replace(index);
                }
            }
            civilization.live.release_command_log(commander).await;
        }
        Commander::Tool(key) => tool_logs::note(civilization, key, tool_log::Item::Command(command)).await,
        Commander::Agent(id) => {
            let log = civilization.live.log(&civilization.store, id).await;
            let item = agent_log::Item::Command(agent_log::Command { r#type: Default::default(), command });
            let _ = lifecycle::note(civilization.store.clone(), id, log, item).await;
        }
    }
}

/// One item appended to the account's command log: its `logs_index`.
async fn append(civilization: &Civilization, account: AccountId, item: command_log::Item) -> Result<u64, logs::Error> {
    let mut conn = civilization.store.logs().await?;
    logs::append(&mut conn, account, item).await
}
