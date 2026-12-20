//! An eager tool's attachments, read anew.

use std::sync::Arc;

use diverge_sdk::daemon::lifecycle::Cause;
use sqlx::PgConnection;

use super::{keep, unkeep};
use crate::containers::ToolKey;
use crate::daemon::Daemon;
use crate::store::{self, tools};

/// What may hold the tool as an eager tool changed: whether any agent
/// is attached to it is read anew from the records, and the tool kept
/// or kept no more by it. The rules:
///
/// 1. **Eager, and had.** A tool whose image's mode is
///    `eager`, that any agent has: declared by its latest
///    registration, or listed on its record — or that a `tools
///    connect` scope is open on, which has it as an agent that lists
///    it does: another daemon's agent that lists the tool has such
///    a scope open for as long as it lists it. Its [`Holds`](crate::containers::Holds) say
///    so — rule 8 of [`idle_tool`](crate::containers::idle_tool) — and
///    it is kept: its supervisor started if it had none, its first
///    start deployed by `cause`.
/// 2. **Anything else** — a lazy tool, an eager tool no agent has,
///    another daemon's tool, a tool whose row is gone — is not
///    held by attachment and is kept no more: its supervisor is
///    stilled, and its run, if one is up, is left to its idle clock,
///    which counts from here.
/// 3. **A store that cannot be read says nothing.** The tool is left
///    as it was, rather than an eager tool let go for want of an
///    answer.
pub async fn held(daemon: &Arc<Daemon>, key: ToolKey, cause: Cause) {
    let attached = match daemon.store.acquire().await {
        Ok(mut conn) => attached(daemon, &mut conn, key).await,
        Err(error) => Err(error),
    };
    // Rule 3.
    let Ok(attached) = attached else {
        return;
    };
    daemon.live.holds(key).await.attached.send_replace(attached);
    if attached {
        // Rule 1.
        keep(daemon, key, cause).await;
    } else {
        // Rule 2.
        unkeep(daemon, key).await;
        daemon.live.release_holds(key).await;
    }
}

/// An agent has the tool no more: [`held`], read anew. A detach deploys nothing.
/// Where the tool is still attached by another way and so still
/// kept, what keeps it is that attachment, which is the cause a start
/// of it would carry.
pub async fn detached(daemon: &Arc<Daemon>, key: ToolKey) {
    held(daemon, key, Cause::Attachment).await;
}

/// Whether the tool is an eager tool an agent has, declared or
/// listed, from the records, or one a connect scope is open on now.
/// Another daemon's tool is never one here.
async fn attached(daemon: &Daemon, conn: &mut PgConnection, key: ToolKey) -> Result<bool, store::Error> {
    let Some(tool) = tools::by_id(conn, key, false).await? else {
        return Ok(false);
    };
    if !tool.is_eager() {
        return Ok(false);
    }
    if daemon.live.tool_connected(key).await {
        return Ok(true);
    }
    tools::holds::held(conn, key).await
}
