//! The agents accounts hold here: see
//! [`accounts agents`](diverge_sdk::civilization::endpoints::accounts::agents).
//!
//! Every request names the account that holds the agent, or none for
//! the client the request is served for, and is judged by the accounts
//! grant over that account — its `agents_…` action — as
//! [`holder`] states.

use std::sync::Arc;

use diverge_sdk::civilization::grant::accounts::Over;
use diverge_sdk::shared::Identity;
use diverge_sdk::shared::mcp::attestation::AccountAgent;
use sqlx::PgConnection;

use crate::civilization::Civilization;
use crate::judge::{self, Standing};
use crate::store::{self, ToolId};

pub mod attach;
pub mod create;
pub mod delete;
pub mod detach;
pub mod get;
pub mod leases;
pub mod list;
pub mod renew;
pub mod tag;
pub mod untag;

/// Whose agent a request is about, as it is judged.
pub enum Holder {
    /// The identity that holds it, which the grants reach.
    Found(Identity),
    /// No account is the one named, and no administrator.
    NotFound,
    /// The grants do not reach it.
    Forbidden,
}

/// The identity a request names — `account`, or the client's own
/// where it names none — judged for `action`. The rules:
///
/// 1. **A client's own where none is named.** A request served for a
///    container, which has no identity, is `Forbidden`.
/// 2. **A stored account** is judged by [`judge::accounts::over`], an
///    administrator — which has no account row — by
///    [`judge::accounts::over_admin`], each read as it is now; an
///    identity that is neither is `NotFound`.
pub async fn holder(conn: &mut PgConnection, civilization: &Civilization, standing: &Standing, account: Option<&Identity>, action: Over) -> Result<Holder, store::Error> {
    if !judge::accounts::holds(standing, action) {
        return Ok(Holder::Forbidden);
    }
    // Rule 1.
    let Some(identity) = account.cloned().or_else(|| standing.identity.clone()) else {
        return Ok(Holder::Forbidden);
    };
    // Rule 2.
    if let Some(row) = store::accounts::by_identity(conn, &identity, false).await? {
        let connected = civilization.live.is_connected(row.id).await;
        return Ok(if judge::accounts::over(standing, action, &row, connected) { Holder::Found(identity) } else { Holder::Forbidden });
    }
    if civilization.authenticator.is_admin(&identity) {
        let tags = store::admins::tags(conn, &identity, false).await?;
        let connected = civilization.live.admins_connected().await.contains(&identity);
        return Ok(if judge::accounts::over_admin(standing, action, &identity, &tags, connected) { Holder::Found(identity) } else { Holder::Forbidden });
    }
    Ok(Holder::NotFound)
}

/// Whether a connect for `holder`'s `agent` holds any of `tools` now:
/// what refuses a detach and a delete.
pub async fn holding(civilization: &Civilization, holder: &Identity, agent: &AccountAgent, tools: &[ToolId]) -> bool {
    for tool in tools {
        let holds = civilization.live.holds(*tool).await;
        let held = holds.attended.holding(holder, agent).await;
        drop(holds);
        civilization.live.release_holds(*tool).await;
        if held {
            return true;
        }
    }
    false
}

/// Every connect for `holder`'s `agent` on each of `tools` told to
/// end: what a detach, a delete and a lease running out do once they
/// are committed.
pub async fn end(civilization: &Arc<Civilization>, holder: &Identity, agent: &AccountAgent, tools: &[ToolId]) {
    for tool in tools {
        let holds = civilization.live.holds(*tool).await;
        holds.attended.end(holder, agent).await;
        drop(holds);
        civilization.live.release_holds(*tool).await;
    }
}
