//! Held, and in use.

use diverge_sdk::civilization::reference;
use sqlx::PgConnection;

use super::{mounters, templated};
use crate::civilization::Civilization;
use crate::store;

/// Whether the volume is held now: a running container has it, or a
/// download, an upload or a transfer of the civilization's is on it. What
/// an edit, a stat, a filetree, a download, an upload and a transfer
/// answer `Held` for, and ask about again once it is free.
pub async fn held(civilization: &Civilization, volume: &reference::Volume) -> bool {
    civilization.live.volume_held(volume).await
}

/// Whether the volume is in use: some agent or tool names it in its
/// mounts, running or not — a tool only while some agent's
/// latest registration declares it — a live template names it in its own,
/// whether or not anything was made from it, an operation is on it, or a FUSE serve of
/// the civilization's serves it to someone — another civilization's container
/// mounting from it. What a delete answers `InUse` for.
pub async fn in_use(conn: &mut PgConnection, civilization: &Civilization, volume: &reference::Volume) -> Result<bool, store::Error> {
    if civilization.live.volume_operating(volume).await || civilization.live.volume_fuse_served(volume).await {
        return Ok(true);
    }
    if templated(conn, volume).await? {
        return Ok(true);
    }
    let (agents, tools) = mounters(conn, volume).await?;
    Ok(!agents.is_empty() || !tools.is_empty())
}
