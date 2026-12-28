//! Deleting the oldest of several logs, by request.

use chrono::{DateTime, SubsecRound as _, Utc};
use sqlx::{AssertSqlSafe, PgConnection};

use super::{Book, Error, signed};

/// How far a delete goes: every limit holds.
#[derive(Debug, Clone, Copy)]
pub struct Limits {
    /// The last `logs_index` to delete, inclusive, in each log.
    pub logs_index_to: Option<u64>,
    /// The latest `created` to delete, inclusive.
    pub created_to: Option<DateTime<Utc>>,
    /// When the request was let through: what was kept from then on
    /// stays.
    pub before: DateTime<Utc>,
}

/// Delete the oldest entries of each of `books`' logs, as far as
/// `limits` go, on the caller's transaction, which makes it all of them
/// or none: how many went. The rules:
///
/// 1. **Up to the first entry past a limit**, and not beyond it, whatever
///    comes after: where the log goes on is one number, so nothing is
///    ever gone from between two entries that stay, though a clock set
///    back left a later entry an earlier time.
/// 2. **No limit passed**, and every entry the log holds as it is read
///    goes. One appended meanwhile is not read, and stays.
/// 3. **The number is kept.** The last number that went is put on the
///    owner's row, and is never lowered: see
///    [`last_number`](super::last_number).
/// 4. **In one order.** The logs are taken by their owners' ids, each
///    once, and so are the owners' rows, so that two deletes at once wait
///    for one another and never on each other.
/// 5. **The owners' rows last**, once every entry is gone, so that nobody
///    who writes one waits for a long log to be deleted.
pub async fn delete<B: Book>(conn: &mut PgConnection, books: &[B], limits: Limits) -> Result<u64, Error> {
    // Rule 4.
    let mut books = books.to_vec();
    books.sort_unstable_by_key(|book| book.owner());
    books.dedup_by_key(|book| book.owner());
    let mut count = 0;
    let mut taken = Vec::new();
    for book in books {
        // Rules 1 and 2.
        let (gone, last): (i64, Option<i32>) = sqlx::query_as(
            "WITH gone AS (
                 DELETE FROM diverge.logs
                  WHERE owner = $1 AND owner_type = $2::TEXT::diverge.log_owner_type
                    AND index < COALESCE(
                        (SELECT past.index FROM diverge.logs AS past
                          WHERE past.owner = $1 AND past.owner_type = $2::TEXT::diverge.log_owner_type
                            AND (past.index > $3 OR past.created > $4 OR past.created >= $5)
                          ORDER BY past.index LIMIT 1)::BIGINT,
                        2147483648)
                 RETURNING index
             )
             SELECT COUNT(*), MAX(index) FROM gone",
        )
        .bind(book.owner())
        .bind(B::OWNER_TYPE)
        .bind(limits.logs_index_to.map(signed))
        .bind(limits.created_to)
        // An entry's time is kept to the microsecond.
        .bind(limits.before.trunc_subsecs(6))
        .fetch_one(&mut *conn)
        .await?;
        count += u64::try_from(gone).unwrap_or(0);
        if let Some(last) = last {
            taken.push((book, last));
        }
    }
    // Rules 3 and 5.
    for (book, last) in taken {
        sqlx::query(AssertSqlSafe(format!("UPDATE {} SET logs_index = GREATEST(logs_index, $2) WHERE id = $1", B::RECORDS)))
            .bind(book.owner())
            .bind(last)
            .execute(&mut *conn)
            .await?;
    }
    Ok(count)
}
