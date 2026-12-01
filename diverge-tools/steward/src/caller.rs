//! Who is calling, as the daemon attests it on the request's header.
//!
//! A `frontend` request and an `api` request each carry `diverge.network`
//! with the caller as JSON, set by the daemon in place of whatever the
//! caller sent. This page is a person's: an agent's or a tool's stamp is
//! refused, as `chat`'s frontend does.

use axum::http::HeaderMap;
use diverge_sdk::shared::mcp::attestation::Caller;

/// The key the daemon stamps.
const KEY: &str = diverge_sdk::shared::mcp::KEY;

/// The person calling, or why this is not a person.
pub fn person(headers: &HeaderMap) -> Result<Caller, String> {
    let Some(value) = headers.get(KEY) else {
        return Err("no caller is stamped on the request".to_string());
    };
    let Ok(text) = value.to_str() else {
        return Err("the caller's stamp is not text".to_string());
    };
    let Ok(caller) = serde_json::from_str::<Caller>(text) else {
        return Err("the caller's stamp does not read".to_string());
    };
    match caller {
        Caller::Client { .. } => Ok(caller),
        Caller::Agent(_) | Caller::Tool { .. } => Err("this page is a person's: an agent's or a tool's stamp is refused".to_string()),
        // A request through a public URL: nobody the daemon knows, and
        // no grant was judged for it. The page speaks for a person who
        // is signed in, so the public is refused as the others are.
        Caller::Public { .. } => Err("this page is a person's: the public's stamp is refused".to_string()),
    }
}

/// The person's subject, for the page's top line: `<username>.<name>`.
pub fn subject(headers: &HeaderMap) -> Option<String> {
    match person(headers).ok()? {
        Caller::Client { identity, .. } => Some(identity.subject),
        _ => None,
    }
}
