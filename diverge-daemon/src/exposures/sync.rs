//! Making what is exposed what the records want.

use std::collections::HashMap;
use std::sync::Arc;

use diverge_sdk::daemon::expose::Exposure;
use diverge_sdk::provider::endpoints::expose::run::client::execute::{self as run, ExecuteError};
use diverge_sdk::provider::endpoints::expose::run::client::request;
use diverge_sdk::provider::endpoints::expose::url::client::execute as url;
use sqlx::PgConnection;
use tokio::sync::{MutexGuard, watch};

use super::check::conflicts;
use super::serve;
use super::table::{Held, Slot};
use super::wanted::{Wanted, entries, exposing, resolve, wanted};
use crate::containers::ToolKey;
use crate::daemon::{Daemon, Kind};
use crate::store;

/// Make the scopes held the scopes the records want, and what every
/// tool shows what each of its entries came to.
///
/// It is called wherever what is wanted, or what may be opened, may
/// have changed: the daemon started; a provider connected, or gone; a
/// standalone tool made, edited or deleted; an agent's registration
/// recorded, which attaches and detaches dependency tools; an agent
/// deleted; a dependency template's tools deleted; an exposure ended
/// by itself. So an exposure is held for as long as its tool has it,
/// and asked for again whenever it may be had. The rules:
///
/// 1. **One at a time.** A sync holds the exposures for its whole
///    length; one asked for meanwhile runs after, and reads the
///    records as they then stand.
/// 2. **What is wanted is read anew**, from the records and from which
///    providers are connected now: see [`wanted`].
/// 3. **What is held and wanted no more is ended first**: its task
///    cancels the scope and reads it to its finish, which is waited
///    for, so that the provider has let the path go before anything
///    asks for it again.
/// 4. **What is wanted and held stays held.** A scope held for the
///    same tool through the same door at the same place is left as it
///    is, its requests in flight with it.
/// 5. **What is wanted and not held is opened**: the provider's base
///    URL asked, then the scope. One that does not open is shown
///    closed, with the reason — rule 6 of
///    [`expose`](diverge_sdk::daemon::expose) — and its tool is
///    started by nothing until it is open, by rule 9. A place another tool's
///    exposure of the daemon's holds is not asked for: it is shown
///    closed, as the provider's `AlreadyExposed` would have it.
/// 6. **Nothing is retried by a clock.** What did not open is asked
///    for again at the next sync, which whatever may have changed it
///    asks for.
/// 7. **The lists are told**, the standalone tools' and the dependency
///    tools', once what is shown is written.
pub async fn sync(daemon: &Arc<Daemon>) {
    // Rule 1.
    let _one = daemon.exposures.syncing.lock().await;
    settle(daemon).await;
}

/// Rules 2 to 7 of [`sync`], for whoever holds the exposures already.
async fn settle(daemon: &Arc<Daemon>) {
    // Rule 2.
    let Ok(wanted) = wanted(daemon).await else {
        return;
    };
    // Rule 3.
    let stale: Vec<Held> = {
        let mut state = daemon.exposures.state.lock().await;
        let gone: Vec<Slot> = state
            .held
            .iter()
            .filter(|(slot, held)| !wanted.iter().any(|want| kept(want, slot, held)))
            .map(|(slot, _)| slot.clone())
            .collect();
        gone.iter().filter_map(|slot| state.held.remove(slot)).collect()
    };
    for held in stale {
        held.stop.send_replace(true);
        let _ = held.task.await;
    }
    // Rules 4 and 5.
    let mut shown: HashMap<_, Vec<Exposure>> = HashMap::new();
    for want in &wanted {
        let came = match &want.provider {
            Err(why) => Err(why.clone()),
            Ok(provider) => {
                let slot = Slot {
                    provider: provider.clone(),
                    path: want.path.clone(),
                };
                let standing = daemon.exposures.state.lock().await.held.get(&slot).map(|held| (kept(want, &slot, held), held.url.clone()));
                match standing {
                    // Rule 4.
                    Some((true, url)) => Ok(url),
                    Some((false, _)) => Err("another exposure of this daemon's has that path on the provider".to_string()),
                    // Rule 5.
                    None => open(daemon, want, slot).await,
                }
            }
        };
        shown.entry(want.tool).or_default().push(Exposure {
            door: want.door,
            provider: want.provider.clone().ok(),
            path: want.path.clone(),
            url: came.clone().ok(),
            closed: came.err(),
        });
    }
    daemon.exposures.state.lock().await.shown = shown;
    // Rule 7.
    daemon.live.changed(Kind::StandaloneTools);
    daemon.live.changed(Kind::DependencyTools);
}

/// [`sync`], on a task of its own: for where what is wanted changed
/// and nothing waits to read what it came to — a provider's
/// connection made, an agent's registration recorded. Nothing awaits
/// it: the lists are told when it is done.
pub fn sync_soon(daemon: &Arc<Daemon>) {
    let daemon = Arc::clone(daemon);
    tokio::spawn(async move { sync(&daemon).await });
}

/// Whether `held`, at `slot`, is the scope `want` wants: the same
/// place, the same tool, the same door.
fn kept(want: &Wanted, slot: &Slot, held: &Held) -> bool {
    want.provider.as_ref().is_ok_and(|provider| *provider == slot.provider) && want.path == slot.path && want.tool == held.tool && want.door == held.door
}

/// Rule 5: open `want` at `slot`, and hold it. Its URL, or why it did
/// not open, in a sentence.
async fn open(daemon: &Arc<Daemon>, want: &Wanted, slot: Slot) -> Result<String, String> {
    let Some(handle) = daemon.live.provider(&slot.provider).await else {
        return Err(format!("the provider {} is not connected", slot.provider));
    };
    let base = url::execute(&handle).await.map_err(|error| format!("the provider's URL could not be asked: {error:?}"))?;
    let exposing = run::execute(&handle, &request::Frame { path: slot.path.clone() }).await.map_err(|error| match error {
        ExecuteError::AlreadyExposed => "the provider already exposes that path for this daemon".to_string(),
        ExecuteError::Unsupported => "the provider does not expose".to_string(),
        ExecuteError::Provider(error) => format!("the provider refused the path: {}", error.0),
        other => format!("the exposure could not be opened: {other:?}"),
    })?;
    let url = format!("{base}/{}", slot.path);
    let (stop, stopped) = watch::channel(false);
    let mut state = daemon.exposures.state.lock().await;
    state.next += 1;
    let id = state.next;
    let task = tokio::spawn(serve::hold(Arc::clone(daemon), id, want.tool, want.door, exposing, stopped));
    state.held.insert(
        slot,
        Held {
            id,
            tool: want.tool,
            door: want.door,
            url: url.clone(),
            stop,
            task,
        },
    );
    Ok(url)
}

/// The exposures of one standalone tool opened before the transaction
/// that wrote them is committed, and the exposures held until it is:
/// what [`trial`] answers, and what its caller [`settles`](Self::settle)
/// once it has committed.
pub struct Trial<'a> {
    /// The exposures, held as a sync holds them.
    _one: MutexGuard<'a, ()>,
}

impl Trial<'_> {
    /// The transaction is committed: what is held and shown is made
    /// what the records now want, as a [`sync`] makes it, with the
    /// exposures still held.
    pub async fn settle(self, daemon: &Arc<Daemon>) {
        settle(daemon).await;
    }
}

/// Open every exposure `tool` has as `conn`'s transaction wrote it,
/// before that transaction is committed: rule 9 of
/// [`expose`](diverge_sdk::daemon::expose), by which a standalone
/// tool is made, or edited, only with every exposure of its open.
/// The [`Trial`] to settle after the commit; or why the tool may not
/// be as written, in a sentence, with nothing left open that this
/// opened. The rules:
///
/// 1. **The exposures are held** from here until the trial is settled
///    or dropped: no sync runs between, to end as unwanted what the
///    uncommitted record wants.
/// 2. **No conflict**: [`conflicts`], judged of this tool.
/// 3. **Every entry of the tool's is open.** One held for this tool
///    through the same door at the same place stays as it is. A place
///    held otherwise — by an entry the edit removes, through the
///    other door — refuses: the entry is removed first, and added
///    after. Every other is opened now, on its provider by
///    [`resolve`]; one with no provider, or that does not open,
///    refuses.
/// 4. **Refused, nothing of it stays**: every scope this opened is
///    ended and read to its finish. What the tool held before is left
///    as it was.
/// 5. **Not committed after all** — the caller's transaction failed —
///    what this opened is wanted by no record, and the next sync ends
///    it.
pub async fn trial<'a>(daemon: &'a Arc<Daemon>, conn: &mut PgConnection, tool: ToolKey) -> Result<Result<Trial<'a>, String>, store::Error> {
    // Rule 1.
    let one = daemon.exposures.syncing.lock().await;
    // Rule 2.
    if let Some(why) = conflicts(conn, &[tool]).await? {
        return Ok(Err(why));
    }
    // Rule 3.
    let exposing = exposing(daemon).await;
    let own: Vec<Wanted> = {
        let entries = entries(conn).await?;
        let mut state = daemon.exposures.state.lock().await;
        entries.iter().filter(|entry| entry.tool == tool).map(|entry| resolve(entry, &exposing, &mut state.picks)).collect()
    };
    let mut opened = Vec::new();
    let mut refused = None;
    for want in &own {
        let provider = match &want.provider {
            Ok(provider) => provider.clone(),
            Err(why) => {
                refused = Some(format!("the exposure at `{}` cannot be opened: {why}", want.path));
                break;
            }
        };
        let slot = Slot {
            provider,
            path: want.path.clone(),
        };
        let standing = daemon.exposures.state.lock().await.held.get(&slot).map(|held| kept(want, &slot, held));
        match standing {
            Some(true) => {}
            Some(false) => {
                refused = Some(format!("the path `{}` is held by another exposure on the provider: remove that one first", want.path));
                break;
            }
            None => match open(daemon, want, slot.clone()).await {
                Ok(_) => opened.push(slot),
                Err(why) => {
                    refused = Some(format!("the exposure at `{}` cannot be opened: {why}", want.path));
                    break;
                }
            },
        }
    }
    let Some(why) = refused else {
        return Ok(Ok(Trial { _one: one }));
    };
    // Rule 4.
    for slot in opened {
        let held = daemon.exposures.state.lock().await.held.remove(&slot);
        if let Some(held) = held {
            held.stop.send_replace(true);
            let _ = held.task.await;
        }
    }
    Ok(Err(why))
}
