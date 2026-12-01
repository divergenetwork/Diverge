//! One tool as a list reports it.

use diverge_sdk::daemon::endpoints::standalone_tools::list::server::response;
use sqlx::PgConnection;

use super::{active, agents_of, deployed, running, templates_of};
use crate::daemon::Daemon;
use crate::store;
use crate::store::tools::{self, Tool};

/// The record as a list reports it: its attachments — to agents and
/// to agent templates — and its image's mode loaded now,
/// whether it is active now, and what each of its exposures came to.
pub async fn report(conn: &mut PgConnection, daemon: &Daemon, tool: &Tool) -> Result<response::Tool, store::Error> {
    let agents = agents_of(conn, tool.id).await?;
    let templates = templates_of(conn, tool.id).await?;
    let mode = tools::mode(conn, tool).await?;
    let mut reported = tool.report(active(daemon, tool.id).await, deployed(daemon, tool.id).await, running(daemon, tool.id).await, agents, templates, mode);
    reported.exposures = daemon.exposures.shown(crate::containers::ToolKey::Record(tool.id)).await;
    Ok(reported)
}
