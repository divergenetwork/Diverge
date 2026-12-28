//! The last number a log has given.

use super::Book;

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
