//! The `expose` section's `url`, read.

/// Read `url`, the `expose` section's, as the URL every base URL
/// begins with and that URL's own path; or why the provider does not
/// take it, a [`Refused`].
///
/// The rules:
///
/// 1. It does not end with `/`. One that does is refused,
///    [`Refused::Slash`], and is not read without it: a base URL is
///    this, `/`, and the two fingerprints, and the URL is written as
///    it is used.
/// 2. It parses as an absolute URL whose scheme is `http` or `https`
///    and which has a host.
/// 3. It has no user and no password, no query and no fragment.
/// 4. What is kept is the URL as it was written.
/// 5. Its path is the prefix every request's path must begin with —
///    see [`route`](super::route) — and is empty for a URL with none.
pub fn address(url: &str) -> Result<(String, String), Refused> {
    // Rule 1.
    if url.ends_with('/') {
        return Err(Refused::Slash);
    }
    // Rule 2.
    let parsed = reqwest::Url::parse(url).map_err(|_| Refused::Form)?;
    if !matches!(parsed.scheme(), "http" | "https") || parsed.host_str().is_none() {
        return Err(Refused::Form);
    }
    // Rule 3.
    if !parsed.username().is_empty() || parsed.password().is_some() || parsed.query().is_some() || parsed.fragment().is_some() {
        return Err(Refused::Form);
    }
    // Rules 4 and 5. A URL with no path parses with the path `/`.
    let prefix = match parsed.path() {
        "/" => String::new(),
        path => path.to_string(),
    };
    Ok((url.to_string(), prefix))
}

/// Why [`address`] does not take a URL.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum Refused {
    /// It ends with `/`: rule 1.
    Slash,
    /// It is not an absolute `http` or `https` URL with a host and
    /// with no user, no query and no fragment: rules 2 and 3.
    Form,
}

impl Refused {
    /// What is wrong with the URL, as a clause that follows its name.
    pub fn why(self) -> &'static str {
        match self {
            Refused::Slash => "ends with `/`, which an expose URL does not",
            Refused::Form => "is not an http or https URL with a host and with no user, query or fragment",
        }
    }
}
