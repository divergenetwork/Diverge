//! The last number a log has given.

use super::{Book, Error, unsigned};
use crate::store::{AgentId, Store};

/// The last number a log of the kind `B` has given, as SQL: the
/// `logs_index` of the latest entry it ever held, `0` for one that never
/// held any. The log's `owner` is the statement's `$1`, and its
/// `owner_type` the statement's `$2`. The rules:
///
/// 1. **The greater of two**: the number of the latest entry the log
///    holds, and the last number [`delete`](super::delete) took from it,
///    which is on the owner's own row and goes only with it. So a log
///    deleted whole goes on from where it was.
/// 2. **At one moment.** It is read within the statement that uses it,
///    and a delete commits the entries gone and the number raised
///    together: no statement sees the one without the other.
/// 3. **An owner on record no more** has given what its log holds.
pub fn last_number<B: Book>() -> String {
    format!(
        "COALESCE(GREATEST(
             (SELECT MAX(index) FROM diverge.logs WHERE owner = $1 AND owner_type = $2::TEXT::diverge.log_owner_type),
             (SELECT logs_index FROM {} WHERE id = $1)
         ), 0)",
        B::RECORDS
    )
}

/// What a delete kept of `agent`'s log on its row, beside the last
/// number that went. All `None` and `0` where nothing was deleted, or
/// the agent is on record no more.
#[derive(Debug, Clone, Copy, Default, PartialEq, Eq)]
pub struct Kept {
    /// The number of the last `inactive` or `undeployed` that went; `0`
    /// where none did.
    pub ended: u64,
    /// The highest id of a structured decision, or of answers to one,
    /// that went.
    pub decision: Option<u64>,
}

/// [`Kept`], as of now. Read after the log, it tells of every delete
/// the log was read without the entries of: each commits the entries
/// gone and this together.
pub async fn kept(store: &Store, agent: AgentId) -> Result<Kept, Error> {
    let mut conn = store.logs().await?;
    let row: Option<(i32, Option<i64>)> = sqlx::query_as("SELECT logs_ended, logs_decision FROM diverge.agents WHERE id = $1").bind(agent.0).fetch_optional(&mut *conn).await?;
    Ok(row.map_or_else(Kept::default, |(ended, decision)| Kept { ended: unsigned(ended), decision: decision.and_then(|id| u64::try_from(id).ok()) }))
}
