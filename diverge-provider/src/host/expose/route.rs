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
/// 1. `path` begins with `prefix`, matched by whole segments: the
///    prefix, and then a `/`. The prefix is taken off. A path that
///    does not begin with it is not one the provider serves: `None`.
///    Where `prefix` is empty — the URL has no path of its own —
///    nothing is taken off, and every path goes on to rule 2.
/// 2. What remains is `/`, three segments none of which is empty, and
///    then nothing or a `/` and anything: the three segments are the
///    issuer, the subject and the exposure's path, and the rest is
///    what follows.
/// 3. Anything else names no exposure: `None`.
pub fn route<'a>(prefix: &str, path: &'a str) -> Option<Route<'a>> {
    // Rule 1.
    let path = path.strip_prefix(prefix).filter(|stripped| stripped.starts_with('/'))?;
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
