//! A logs request's filter over one item, in either book.

use chrono::{DateTime, Utc};
use diverge_sdk::daemon::endpoints::logs::client::request::Types;

/// Whether an item is one the request asks for, by its kind — `name`,
/// as its own `type` carries it — and the time span. The index span
/// is the reader's: it chooses which items to look at, and this says
/// which of those to send. Which kinds are asked for is
/// [`Types`]'s to say: those it lists, or every one but them; none
/// given, every kind.
pub fn matches(
    types: Option<&Types>,
    created_from: Option<DateTime<Utc>>,
    created_to: Option<DateTime<Utc>>,
    name: &str,
    created: DateTime<Utc>,
) -> bool {
    types.is_none_or(|types| types.admits(name))
        && created_from.is_none_or(|from| created >= from)
        && created_to.is_none_or(|to| created <= to)
}
