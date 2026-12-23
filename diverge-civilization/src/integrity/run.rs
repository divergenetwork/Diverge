//! The pass itself.

use std::path::{Path, PathBuf};

use chrono::Utc;
use diverge_sdk::civilization::{agent_log, tool_log};
use futures_util::StreamExt as _;
use futures_util::stream;

use super::{BOOKS, Closed, Error, admins, close, count_errors, errors_counted, mark_errors_counted, mark_upgraded, owned, upgrade, upgraded};
use crate::containers::ToolKey;
use crate::logs;
use crate::store::{self, AgentId, Store, ToolId, agents, tools};

/// How many log folders are mended at once: each holds two files
/// open, and a civilization may keep many thousands of logs.
const AT_ONCE: usize = 16;

/// One log folder to mend, and whose it is.
#[derive(Debug)]
enum Folder {
    /// An agent's: a run's log.
    Agent(AgentId),
    /// A tool's: a run's log.
    Tool(ToolKey),
    /// A command log, an account's or an administrator's: it holds no
    /// run, and only its files are made whole.
    Commands(PathBuf),
}

/// The civilization's state under `logs` and in `store` made whole: see
/// [`integrity`](super) for the rules and their order.
pub async fn run(store: &Store, logs: &Path) -> Result<(), Error> {
    let mut folders = Vec::new();
    {
        // Rule 1, book after book on the one connection: each is one
        // query and one listing.
        let mut conn = store.acquire().await?;
        for (folder, table) in BOOKS {
            for id in owned(&mut conn, logs, folder, table).await? {
                folders.push(match folder {
                    "agents" => Folder::Agent(AgentId(id)),
                    "tool_logs" => Folder::Tool(ToolId(id)),
                    _ => Folder::Commands(logs.join(folder).join(id.to_string())),
                });
            }
        }
    }
    folders.extend(admins(logs).await?.into_iter().map(Folder::Commands));
    // Rules 2 and 3 are each done until its pass has once been done
    // whole.
    let passes = Passes { upgrading: !upgraded(logs).await?, counting: !errors_counted(logs).await? };
    // Rules 2 to 6 over the folders.
    let mended = async {
        let mut mending = stream::iter(folders).map(|folder| mend(store, logs, folder, passes)).buffer_unordered(AT_ONCE);
        while let Some(mended) = mending.next().await {
            mended?;
        }
        Ok::<(), Error>(())
    };
    mended.await?;
    // Each pass's marker, made last: a death before it does the pass
    // again.
    if passes.upgrading {
        mark_upgraded(logs).await?;
    }
    if passes.counting {
        mark_errors_counted(logs).await?;
    }
    Ok(())
}

/// Which of the passes that bring old logs forward this start makes.
#[derive(Debug, Clone, Copy)]
struct Passes {
    /// Rule 2: agents' logs written by 1.0.2.
    upgrading: bool,
    /// Rule 3: logs written before errors were counted.
    counting: bool,
}

/// One folder: an agent's log brought forward from 1.0.2, and a run's
/// log's errors counted, where `passes` says; its files made whole;
/// then — a run's log — the run it still holds deployed closed, and its
/// record told. In that order, since a pass finishes a rewrite cut
/// short before anything reads the files, and a run is closed by
/// appending to files that are whole.
async fn mend(store: &Store, logs: &Path, folder: Folder, passes: Passes) -> Result<(), Error> {
    use crate::logs::Book as _;
    match folder {
        Folder::Commands(dir) => Ok(logs::repair(&dir).await?),
        Folder::Agent(id) => {
            if passes.upgrading {
                upgrade(&id.dir(logs)).await?;
            }
            if passes.counting {
                count_errors::<agent_log::ItemWrapper>(&id.dir(logs), true).await?;
            }
            logs::repair(&id.dir(logs)).await?;
            let Some(Closed { provider, active }) = close(logs, id).await? else {
                return Ok(());
            };
            let now = Utc::now();
            let mut conn = store.acquire().await?;
            agents::set_deployed(&mut conn, id, &provider, now).await?;
            if active {
                agents::set_active(&mut conn, id, now).await?;
            }
            Ok(())
        }
        Folder::Tool(key) => {
            if passes.counting {
                count_errors::<tool_log::ItemWrapper>(&key.dir(logs), false).await?;
            }
            logs::repair(&key.dir(logs)).await?;
            let Some(Closed { provider, active }) = close(logs, key).await? else {
                return Ok(());
            };
            let now = Utc::now();
            let mut conn = store.acquire().await?;
            let _ = provider;
            told(&mut conn, key, now, active).await?;
            Ok(())
        }
    }
}

/// A tool's record told its run went down at `now`, and stopped
/// working then where it was `active`.
async fn told(conn: &mut sqlx::PgConnection, key: ToolKey, now: chrono::DateTime<Utc>, active: bool) -> Result<(), store::Error> {
    tools::set_deployed(conn, key, now).await?;
    if active {
        tools::set_active(conn, key, now).await?;
    }
    Ok(())
}
