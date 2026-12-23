//! This civilization's agents as other civilizations hold them, kept in step.
//!
//! An agent that lists a tool of another civilization's is held on that
//! civilization, by this civilization's account there, as one of that account's
//! [`accounts agents`](diverge_sdk::civilization::endpoints::accounts::agents),
//! with exactly the tools of that civilization and route it lists attached;
//! and this civilization keeps a record of each — `agents_external`, see
//! [`store::agents_external`]. What is stored is only what is wanted:
//! the other civilization brought to match this one, or the agent deleted
//! there where it should no longer be. This civilization never knows what the
//! other holds, only what it last answered. The rules:
//!
//! 1. **A sync makes it match.** [`sync`] reads what the agent lists
//!    of that civilization and route now. None: the agent is deleted there
//!    — one not held counts as deleted — and the record goes. Some:
//!    the agent is made there, or renewed where it is held already;
//!    its tools there are read, and those it lacks attached and those
//!    it should not have detached; the record is in step, with the
//!    end of the lease there.
//! 2. **One at a time for each record.** Two syncs of one agent and
//!    one civilization and route take turns, each reading what is wanted
//!    afresh.
//! 3. **A sync that fails is pending,** its error kept, and is tried
//!    again: 5 seconds after the first failure, twice as long after
//!    each that follows, to 5 minutes. One that succeeds ends the
//!    tries.
//! 4. **What starts one.** Listing a tool of another civilization's — which
//!    waits for it and fails with it — taking one off, deleting the
//!    agent, the agent's deployment, a connect the other civilization
//!    refuses as not attached, and the civilization's start.
//! 5. **Renewed every 24 hours,** and at the start: every record is
//!    synced again. A record whose lease there has ended is dropped
//!    first, and made again by that sync where the agent still lists
//!    a tool there.
//! 6. **The agent is named as the other civilization holds it:** this
//!    civilization's own identity, and the agent's template and index here.

use std::collections::HashMap;
use std::sync::Arc;
use std::time::Duration;

use chrono::Utc;
use diverge_sdk::civilization::endpoints::accounts::agents::{attach, create, delete, detach, get};
use diverge_sdk::civilization::reference::Remote;
use diverge_sdk::shared::mcp::attestation::AccountAgent;
use diverge_sdk::shared::relay::Relay;
use tokio::sync::Mutex;
use tokio::task::AbortHandle;

use crate::civilization::{Civilization, Kind};
use crate::civilizations;
use crate::store::{self, agents_external};

pub use agents_external::Pair;

/// The first wait before a failed sync is tried again, and the
/// longest: rule 3.
const RETRY: (Duration, Duration) = (Duration::from_secs(5), Duration::from_secs(300));

/// How often every record is renewed: rule 5.
const RENEW: Duration = Duration::from_secs(24 * 60 * 60);

/// What the civilization keeps of the syncs: the turn of each record, and
/// the try owed to each that failed.
#[derive(Debug, Default)]
pub struct Externals {
    /// One lock for each record: rule 2.
    turns: Mutex<HashMap<Pair, Arc<Mutex<()>>>>,
    /// The try owed to each record that failed, and the wait after it
    /// should it fail again: rule 3.
    owed: Mutex<HashMap<Pair, (AbortHandle, Duration)>>,
}

/// Bring the record of `pair` in step now: rules 1 and 2. The error,
/// in words, where it could not be; the record is then pending.
pub async fn sync(civilization: &Arc<Civilization>, pair: &Pair) -> Result<(), String> {
    let turn = {
        let mut turns = civilization.live.externals.turns.lock().await;
        Arc::clone(turns.entry(pair.clone()).or_default())
    };
    let _turn = turn.lock().await;
    let outcome = attempt(civilization, pair).await;
    let recorded = async {
        let mut conn = civilization.store.acquire().await?;
        match &outcome {
            Ok(Some(expires)) => agents_external::synced(&mut conn, pair, *expires).await?,
            Ok(None) => {
                agents_external::delete(&mut conn, pair).await?;
            }
            Err(why) => {
                if !agents_external::desired(&mut conn, pair).await?.is_empty() || agents_external::find(&mut conn, pair).await?.is_some() {
                    agents_external::want(&mut conn, pair).await?;
                    agents_external::failed(&mut conn, pair, why).await?;
                }
            }
        }
        Ok::<_, store::Error>(())
    }
    .await;
    civilization.live.changed(Kind::Agents);
    match (outcome, recorded) {
        (Ok(_), Ok(())) => {
            if let Some((owed, _)) = civilization.live.externals.owed.lock().await.remove(pair) {
                owed.abort();
            }
            Ok(())
        }
        (Err(why), _) => Err(why),
        (Ok(_), Err(error)) => Err(error.to_string()),
    }
}

/// Sync `pair` on a task of its own, and try it again while it fails:
/// rule 3.
pub fn soon(civilization: &Arc<Civilization>, pair: Pair) {
    let civilization = Arc::clone(civilization);
    tokio::spawn(async move {
        if sync(&civilization, &pair).await.is_err() {
            owe(&civilization, pair).await;
        }
    });
}

/// A try owed to `pair`, after the wait its failures have come to:
/// rule 3. A try owed already is replaced, its wait carried on.
async fn owe(civilization: &Arc<Civilization>, pair: Pair) {
    let mut owed = civilization.live.externals.owed.lock().await;
    let wait = match owed.remove(&pair) {
        Some((handle, wait)) => {
            handle.abort();
            wait
        }
        None => RETRY.0,
    };
    let task = tokio::spawn(retry(Arc::clone(civilization), pair.clone(), wait));
    owed.insert(pair, (task.abort_handle(), (wait * 2).min(RETRY.1)));
}

/// The tries owed to `pair`, each after its wait, the wait doubled
/// after each that fails, until one succeeds — whose sync lets this go.
async fn retry(civilization: Arc<Civilization>, pair: Pair, mut wait: Duration) {
    loop {
        tokio::time::sleep(wait).await;
        if sync(&civilization, &pair).await.is_ok() {
            return;
        }
        wait = (wait * 2).min(RETRY.1);
        if let Some(entry) = civilization.live.externals.owed.lock().await.get_mut(&pair) {
            entry.1 = (wait * 2).min(RETRY.1);
        }
    }
}

/// Every record of the agent of `template`, numbered `index`, and every
/// civilization and route it lists a tool of, synced on tasks of their own:
/// what its delete starts.
pub async fn agent(civilization: &Arc<Civilization>, template: &str, index: u64) {
    for pair in pairs(civilization, template, index).await {
        soon(civilization, pair);
    }
}

/// What the agent's deployment starts, before it is served its tools:
/// each record that is pending, or each pair it lists with no record
/// yet, synced and waited for, so that its connects find it held
/// there; each in step synced on a task of its own. A sync that fails
/// here is tried again, and the deployment goes on: its connects say
/// what they find.
pub async fn ready(civilization: &Arc<Civilization>, template: &str, index: u64) {
    for pair in pairs(civilization, template, index).await {
        let pending = async {
            let mut conn = civilization.store.acquire().await?;
            Ok::<_, store::Error>(agents_external::find(&mut conn, &pair).await?.is_none_or(|record| record.pending))
        }
        .await
        .unwrap_or(true);
        if pending {
            if sync(civilization, &pair).await.is_err() {
                owe(civilization, pair).await;
            }
        } else {
            soon(civilization, pair);
        }
    }
}

/// Every record of the agent, and every civilization and route it lists a
/// tool of.
async fn pairs(civilization: &Arc<Civilization>, template: &str, index: u64) -> Vec<Pair> {
    let pairs = async {
        let mut conn = civilization.store.acquire().await?;
        let mut pairs: Vec<Pair> = agents_external::of_agent(&mut conn, template, index).await?.into_iter().map(|record| Pair { template: record.template, index: record.index, remote: record.remote }).collect();
        for pair in agents_external::listed_pairs(&mut conn).await? {
            if pair.template == template && pair.index == index && !pairs.contains(&pair) {
                pairs.push(pair);
            }
        }
        Ok::<_, store::Error>(pairs)
    }
    .await;
    pairs.unwrap_or_default()
}

/// Rule 5, for the civilization's life: every record, and every pair some
/// agent lists, synced at the start and every 24 hours after, a record
/// whose lease there has ended dropped first.
pub async fn keep(civilization: Arc<Civilization>) {
    let mut stop = civilization.stop.subscribe();
    loop {
        let pairs = async {
            let mut conn = civilization.store.acquire().await?;
            for ended in agents_external::expired(&mut conn, Utc::now()).await? {
                agents_external::delete(&mut conn, &Pair { template: ended.template, index: ended.index, remote: ended.remote }).await?;
            }
            let mut pairs: Vec<Pair> = agents_external::all(&mut conn).await?.into_iter().map(|record| Pair { template: record.template, index: record.index, remote: record.remote }).collect();
            for pair in agents_external::listed_pairs(&mut conn).await? {
                if !pairs.contains(&pair) {
                    pairs.push(pair);
                }
            }
            Ok::<_, store::Error>(pairs)
        }
        .await;
        civilization.live.changed(Kind::Agents);
        for pair in pairs.unwrap_or_default() {
            soon(&civilization, pair);
        }
        tokio::select! {
            () = tokio::time::sleep(RENEW) => {}
            _ = stop.changed() => return,
        }
    }
}

/// Ask the other civilization once to delete the agent of `pair`, without
/// waiting and without trying again: what an `agents delete_external`
/// does after its record is gone.
pub fn forget(civilization: &Arc<Civilization>, pair: Pair) {
    let civilization = Arc::clone(civilization);
    tokio::spawn(async move {
        let Ok(agent) = named(&civilization, &pair) else {
            return;
        };
        let Ok(picked) = pick(&civilization, &pair.remote).await else {
            return;
        };
        let _ = delete::client::execute::execute(&picked, &delete::client::request::Frame { account: None, agent, relay: relay(&pair.remote) }).await;
    });
}

/// The agent of `pair` as the other civilization holds it: rule 6.
fn named(civilization: &Civilization, pair: &Pair) -> Result<AccountAgent, String> {
    let own = civilization.authenticator.own().ok_or_else(|| "this civilization has no identity of its own to name its agent by".to_string())?;
    Ok(AccountAgent { civilization_issuer: own.issuer.clone(), civilization_subject: own.subject.clone(), template: pair.template.clone(), index: pair.index })
}

/// The route beyond the record, as a request's `relay`.
fn relay(remote: &Remote) -> Option<Relay> {
    (!remote.route.is_empty()).then(|| Relay(remote.route.clone()))
}

/// A connection to the civilization record `remote` names.
async fn pick(civilization: &Arc<Civilization>, remote: &Remote) -> Result<crate::pool::Picked, String> {
    let record = {
        let mut conn = civilization.store.acquire().await.map_err(|error| error.to_string())?;
        store::civilizations::by_id(&mut conn, remote.civilization, false).await.map_err(|error| error.to_string())?
    };
    let Some(record) = record else {
        return Err(format!("no remote civilization's record has the ID `{}`", remote.civilization));
    };
    civilizations::pick(civilization, &record).await.map_err(|fail| fail.to_string())
}

/// Rule 1: the other civilization brought in step. `Some` with the end of
/// the lease there where the agent is held, `None` where it is deleted.
async fn attempt(civilization: &Arc<Civilization>, pair: &Pair) -> Result<Option<chrono::DateTime<Utc>>, String> {
    let (desired, record) = {
        let mut conn = civilization.store.acquire().await.map_err(|error| error.to_string())?;
        (agents_external::desired(&mut conn, pair).await.map_err(|error| error.to_string())?, agents_external::find(&mut conn, pair).await.map_err(|error| error.to_string())?)
    };
    if desired.is_empty() && record.is_none() {
        return Ok(None);
    }
    let agent = named(civilization, pair)?;
    let picked = pick(civilization, &pair.remote).await?;
    let relay = relay(&pair.remote);
    if desired.is_empty() {
        let request = delete::client::request::Frame { account: None, agent, relay };
        return match delete::client::execute::execute(&picked, &request).await.map_err(|error| error.to_string())? {
            delete::server::response::Frame::Deleted | delete::server::response::Frame::NotFound => Ok(None),
            delete::server::response::Frame::Held => Err("a connect for the agent still holds one of its tools there".to_string()),
            delete::server::response::Frame::Forbidden => Err("the civilization does not allow this civilization to delete the agent".to_string()),
            delete::server::response::Frame::Error(error) => Err(format!("the civilization could not delete the agent: {}", error.0)),
        };
    }
    let request = create::client::request::Frame { account: None, agent: agent.clone(), relay: relay.clone() };
    let expires = match create::client::execute::execute(&picked, &request).await.map_err(|error| error.to_string())? {
        create::server::response::Frame::Created(lease) | create::server::response::Frame::Exists(lease) => lease.expires,
        create::server::response::Frame::NotFound => return Err("the civilization has no account this civilization is".to_string()),
        create::server::response::Frame::Forbidden => return Err("the civilization does not allow this civilization to hold the agent".to_string()),
        create::server::response::Frame::Error(error) => return Err(format!("the civilization could not hold the agent: {}", error.0)),
    };
    let request = get::client::request::Frame { account: None, agent: agent.clone(), relay: relay.clone() };
    let held = match get::client::execute::execute(&picked, &request).await.map_err(|error| error.to_string())? {
        get::server::response::Frame::Found(held) => held.tools.into_keys().collect::<Vec<String>>(),
        get::server::response::Frame::NotFound => return Err("the civilization lost the agent as it was made".to_string()),
        get::server::response::Frame::Forbidden => return Err("the civilization does not allow this civilization to read the agent".to_string()),
        get::server::response::Frame::Error(error) => return Err(format!("the civilization could not read the agent: {}", error.0)),
    };
    for tool in desired.iter().filter(|tool| !held.contains(tool)) {
        let request = attach::client::request::Frame { account: None, agent: agent.clone(), tool: tool.clone(), relay: relay.clone() };
        match attach::client::execute::execute(&picked, &request).await.map_err(|error| error.to_string())? {
            attach::server::response::Frame::Attached => {}
            attach::server::response::Frame::NotFound => return Err("the civilization lost the agent as its tools were attached".to_string()),
            attach::server::response::Frame::NoTool => return Err(format!("the civilization has no tool `{tool}` that is nobody's in particular")),
            attach::server::response::Frame::Forbidden => return Err(format!("the civilization does not allow this civilization to attach the tool `{tool}`")),
            attach::server::response::Frame::Error(error) => return Err(format!("the civilization could not attach the tool `{tool}`: {}", error.0)),
        }
    }
    for tool in held.iter().filter(|tool| !desired.contains(tool)) {
        let request = detach::client::request::Frame { account: None, agent: agent.clone(), tool: tool.clone(), relay: relay.clone() };
        match detach::client::execute::execute(&picked, &request).await.map_err(|error| error.to_string())? {
            detach::server::response::Frame::Detached | detach::server::response::Frame::NotFound => {}
            detach::server::response::Frame::Held => return Err(format!("a connect for the agent still holds the tool `{tool}` there")),
            detach::server::response::Frame::Forbidden => return Err(format!("the civilization does not allow this civilization to detach the tool `{tool}`")),
            detach::server::response::Frame::Error(error) => return Err(format!("the civilization could not detach the tool `{tool}`: {}", error.0)),
        }
    }
    Ok(Some(expires))
}
