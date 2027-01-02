//! A list of exposures, held to what a list may be.

use diverge_sdk::civilization::expose::{Expose, path};

/// Why `entries` is not a list of exposures a template may
/// name, in a sentence, or `None` where it is. The rules:
///
/// 1. **A path named is a path.** One
///    [`path::valid`] states: not empty, of letters, digits, `-`,
///    `.`, `_` and `~`, and neither `.` nor `..`.
/// 2. **No two alike**: rule 7 of
///    [`expose`](diverge_sdk::civilization::expose). Two entries are alike
///    where they are at the same path: both name it, or both name
///    none through the same door.
pub fn check(entries: &[Expose]) -> Option<String> {
    for (index, entry) in entries.iter().enumerate() {
        // Rule 1.
        if let Some(named) = &entry.path
            && !path::valid(named)
        {
            return Some(format!("`{named}` is not a path an exposure may have"));
        }
        // Rule 2.
        let alike = entries[..index].iter().any(|earlier| match (&earlier.path, &entry.path) {
            (Some(one), Some(other)) => one == other,
            (None, None) => earlier.door == entry.door,
            _ => false,
        });
        if alike {
            return Some("two of the exposures are alike: the same path, or the same door with no path".to_string());
        }
    }
    None
}
