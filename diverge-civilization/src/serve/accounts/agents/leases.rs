//! The leases of the agents accounts hold, run out.

use std::sync::Arc;

use chrono::Utc;
use tokio::sync::broadcast::error::RecvError;

use crate::containers;
use crate::civilization::{Civilization, Kind};
use crate::store::{self, accounts_agents};

/// Delete every agent an account holds whose lease has ended, for the
/// civilization's life. The rules:
///
/// 1. **At the start, then at each end.** The records are read at the
///    start, and again when the earliest lease ends; and again at
///    every change to them, which may bring an end nearer or take it
///    away. No clock ticks while nothing is held.
/// 2. **As a delete, but never refused.** Each record ended is deleted
///    under the lock of every one of its tools' templates, then every
///    connect for the agent on them is ended and the tools are looked
///    at — whether or not a connect holds one: the lease is over.
/// 3. **A failure waits for the next change** or the next end, and
///    the records are read again then.
/// 4. **Over with the civilization.**
pub async fn keep(civilization: Arc<Civilization>) {
    let mut changes = civilization.live.changes();
    let mut stop = civilization.stop.subscribe();
    loop {
        // Rules 1 and 3.
        let next = match run_out(&civilization).await {
            Ok(next) => next,
            Err(_) => None,
        };
        let wait = async {
            match next {
                Some(at) => tokio::time::sleep((at - Utc::now()).to_std().unwrap_or_default()).await,
                None => std::future::pending::<()>().await,
            }
        };
        tokio::select! {
            () = wait => {}
            changed = changes.recv() => match changed {
                Ok(Kind::AccountsAgents) | Err(RecvError::Lagged(_)) => {}
                Ok(_) => continue,
                Err(RecvError::Closed) => return,
            },
            // Rule 4.
            _ = stop.changed() => return,
        }
    }
}

/// Every record whose lease has ended, deleted by rule 2; then when
/// the next lease ends, if any record is left.
async fn run_out(civilization: &Arc<Civilization>) -> Result<Option<chrono::DateTime<Utc>>, store::Error> {
    let ended = {
        let mut conn = civilization.store.acquire().await?;
        accounts_agents::expired(&mut conn, Utc::now()).await?
    };
    for held in ended {
        let templates: Vec<String> = held.tools.iter().map(|(_, template)| template.clone()).collect();
        let tools: Vec<_> = held.tools.iter().map(|(tool, _)| *tool).collect();
        let mut tx = civilization.store.begin().await?;
        store::tools::lock_all(&mut tx, &templates).await?;
        accounts_agents::delete(&mut tx, held.id).await?;
        tx.commit().await?;
        super::end(civilization, &held.holder, &held.agent, &tools).await;
        containers::reap_now(civilization, &templates).await;
        civilization.live.changed(Kind::AccountsAgents);
        civilization.live.changed(Kind::Tools);
    }
    let mut conn = civilization.store.acquire().await?;
    accounts_agents::next_expiry(&mut conn).await
}
