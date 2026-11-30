//! The `expose` section's `url`, read.

/// Read `url`, the `expose` section's, as the URL every base URL
/// begins with and that URL's own path: `None` for one the provider
/// does not take.
///
/// The rules:
///
/// 1. It parses as an absolute URL whose scheme is `http` or `https`
///    and which has a host.
/// 2. It has no user and no password, no query and no fragment.
/// 3. What is kept is the URL as it was written, less every trailing
///    `/`: a base URL is this, `/`, and the two fingerprints.
/// 4. Its path, less every trailing `/`, is the prefix a request's
///    path may arrive with — see [`route`](super::route) — and is
///    empty for a URL with none.
pub fn address(url: &str) -> Option<(String, String)> {
    // Rule 1.
    let parsed = reqwest::Url::parse(url).ok()?;
    if !matches!(parsed.scheme(), "http" | "https") || parsed.host_str().is_none() {
        return None;
    }
    // Rule 2.
    if !parsed.username().is_empty() || parsed.password().is_some() || parsed.query().is_some() || parsed.fragment().is_some() {
        return None;
    }
    // Rules 3 and 4.
    Some((url.trim_end_matches('/').to_string(), parsed.path().trim_end_matches('/').to_string()))
}
