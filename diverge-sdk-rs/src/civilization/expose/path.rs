//! The path of an exposure: the last part of its URL.

/// Whether `path` is one an exposure may have.
///
/// The rules:
///
/// 1. It is not empty.
/// 2. Every character of it is an ASCII letter, an ASCII digit, `-`,
///    `.`, `_` or `~`. It therefore holds no `/`, and is exactly one
///    segment of a URL's path, written as it is with nothing escaped.
/// 3. It is neither `.` nor `..`.
///
/// A list of entries that names one that is not is the error of whatever
/// names the list, and nothing is made.
pub fn valid(path: &str) -> bool {
    // Rule 1.
    if path.is_empty() {
        return false;
    }
    // Rule 2.
    if !path.bytes().all(|byte| byte.is_ascii_alphanumeric() || matches!(byte, b'-' | b'.' | b'_' | b'~')) {
        return false;
    }
    // Rule 3.
    path != "." && path != ".."
}
