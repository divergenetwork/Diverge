//! A list of exposures, held to what a list may be.

use diverge_sdk::daemon::expose::Expose;
use diverge_sdk::provider::endpoints::expose::path;
use sqlx::PgConnection;

use crate::store;

/// Why `entries` is not a list of exposures a template or a tool may
/// name, in a sentence, or `None` where it is. The rules:
///
/// 1. **A path named is a path.** One
///    [`path::valid`] states: not empty, of letters, digits, `-`,
///    `.`, `_` and `~`, and neither `.` nor `..`.
/// 2. **A provider named is on record**, its row held shared in the
///    caller's transaction, as a mount's provider is: a delete of it
///    waits, and then finds the record naming it.
/// 3. **No two alike**: rule 7 of
///    [`expose`](diverge_sdk::daemon::expose). Two entries that name
///    the same provider, or both none, are alike where they name the
///    same path, and where they name no path and the same door.
pub async fn check(conn: &mut PgConnection, entries: &[Expose]) -> Result<Option<String>, store::Error> {
    for (index, entry) in entries.iter().enumerate() {
        // Rule 1.
        if let Some(named) = &entry.path
            && !path::valid(named)
        {
            return Ok(Some(format!("`{named}` is not a path an exposure may have")));
        }
        // Rule 2.
        if let Some(provider) = &entry.provider
            && !store::providers::share(conn, provider).await?
        {
            return Ok(Some(format!("no provider is known as {provider}")));
        }
        // Rule 3.
        let alike = entries[..index].iter().any(|earlier| {
            earlier.provider == entry.provider
                && match (&earlier.path, &entry.path) {
                    (Some(one), Some(other)) => one == other,
                    (None, None) => earlier.door == entry.door,
                    _ => false,
                }
        });
        if alike {
            return Ok(Some("two of the exposures are alike: the same provider, and the same path or the same door with no path".to_string()));
        }
    }
    Ok(None)
}
