//! A request's path, read as an exposure's URL and what follows it.

/// The parts of a request's path: whose exposure it names, and what
/// follows the exposure's own path.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub struct Route<'a> {
    /// The issuer's fingerprint, as the path wrote it.
    pub issuer: &'a str,
    /// The subject's fingerprint, as the path wrote it.
    pub subject: &'a str,
    /// The exposure's path.
    pub path: &'a str,
    /// What follows the exposure's path: empty, or beginning with `/`.
    pub rest: &'a str,
}

/// Read `path`, a request's path with no query, as
/// `/<issuer fingerprint>/<subject fingerprint>/<path>` and what
/// follows. `prefix` is the path of the configured `url`, with no
/// trailing `/`, empty where the URL has none.
///
/// The rules:
///
/// 1. Where `prefix` is not empty and `path` begins with it, followed
///    by `/`, the prefix is taken off first: what stands in front of
///    the port may hand a request on with the URL's own path or
///    without it, and both are read alike.
/// 2. What remains is `/`, three segments none of which is empty, and
///    then nothing or a `/` and anything: the three segments are the
///    issuer, the subject and the exposure's path, and the rest is
///    what follows.
/// 3. Anything else names no exposure: `None`.
pub fn route<'a>(prefix: &str, path: &'a str) -> Option<Route<'a>> {
    // Rule 1.
    let path = match path.strip_prefix(prefix) {
        Some(stripped) if !prefix.is_empty() && stripped.starts_with('/') => stripped,
        _ => path,
    };
    // Rule 2.
    let after = path.strip_prefix('/')?;
    let (issuer, after) = after.split_once('/')?;
    let (subject, after) = after.split_once('/')?;
    let (path, rest) = match after.find('/') {
        Some(at) => after.split_at(at),
        None => (after, ""),
    };
    // Rule 3.
    if issuer.is_empty() || subject.is_empty() || path.is_empty() {
        return None;
    }
    Some(Route { issuer, subject, path, rest })
}
