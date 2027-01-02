//! One HTTP request, to the tool whose path it is for.

use std::sync::Arc;

use axum::body::Body;
use axum::extract::Request;
use axum::http::StatusCode;
use axum::http::header::UPGRADE;
use axum::response::Response;
use diverge_sdk::civilization::expose::Door as Exposed;
use diverge_sdk::shared::containers::frontend::request::Head;
use diverge_sdk::shared::containers::{api, frontend};
use diverge_sdk::shared::mcp::{self, attestation::Caller as Attested};
use tokio::sync::oneshot;

use super::forward::{Caller, forward};
use crate::civilization::Civilization;
use crate::containers::Door;
use crate::store;
use crate::store::tools::exposures;

/// Answer `request`, which is for no path of the civilization's own, as an
/// exposure's. The rules, which are those of
/// [`expose`](diverge_sdk::civilization::expose):
///
/// 1. **Whose it is.** The first segment of the request's path, as it is
///    written, is the exposure's path. One that is no tool's, or whose tool
///    nothing has, is answered `404`.
/// 2. **What it asks for.** What follows the exposure's path, query
///    included, goes beneath the door's prefix, `/frontend` or `/api`, and
///    is `/` where nothing follows. A path the door may not
///    reach, as [`beneath`](Head::beneath) states, is answered `404`.
/// 3. **The caller is the public.** Every header named
///    [`KEY`](mcp::KEY), in any case, is removed, and one is set to
///    [`Public`](Attested::Public) with a scope minted for this one
///    request. Every other header goes as it came, in its order.
/// 4. **A request not served** is answered `502` where its exposure is
///    there, and gives no word of why.
///
/// The request is carried by a task of its own, [`forward`], whose response
/// this waits for: this future is dropped when the caller hangs up before
/// the response's head, which the task reads as the caller gone.
pub async fn serve(civilization: &Arc<Civilization>, mut request: Request) -> Response {
    let uri = request.uri().clone();
    // Rule 1.
    let Some((path, rest)) = split(uri.path()) else {
        return status(StatusCode::NOT_FOUND);
    };
    let exposed = match find(civilization, path).await {
        Ok(Some(exposed)) => exposed,
        Ok(None) => return status(StatusCode::NOT_FOUND),
        // Rule 4.
        Err(_) => return status(StatusCode::BAD_GATEWAY),
    };
    let (door, prefix) = match exposed.door {
        Exposed::Frontend => (Door::Frontend, frontend::request::PREFIX),
        Exposed::Api => (Door::Api, api::request::PREFIX),
    };
    // Rule 2.
    let query = uri.query().map(|query| format!("?{query}")).unwrap_or_default();
    // Rule 3.
    let mut headers: Vec<(String, String)> = request
        .headers()
        .iter()
        .filter(|(name, _)| !name.as_str().eq_ignore_ascii_case(mcp::KEY))
        .map(|(name, value)| (name.as_str().to_string(), String::from_utf8_lossy(value.as_bytes()).into_owned()))
        .collect();
    headers.push((mcp::KEY.to_string(), mcp::header(&Attested::Public { scope: uuid::Uuid::new_v4().to_string() })));
    let head = Head {
        method: request.method().as_str().to_string(),
        path: format!("{prefix}{rest}{query}"),
        headers,
    };
    if !head.beneath(prefix) {
        return status(StatusCode::NOT_FOUND);
    }
    // A request that asks to switch protocols keeps its connection for
    // the switch; any other has none to keep.
    let upgrade = request.headers().contains_key(UPGRADE).then(|| hyper::upgrade::on(&mut request));
    let (respond, response) = oneshot::channel();
    let caller = Caller {
        body: request.into_body().into_data_stream(),
        upgrade,
        respond,
    };
    tokio::spawn(forward(Arc::clone(civilization), exposed.tool, door, head, caller));
    // Rule 4.
    response.await.unwrap_or_else(|_| status(StatusCode::BAD_GATEWAY))
}

/// The exposure at `path`, where something has its tool.
async fn find(civilization: &Civilization, path: &str) -> Result<Option<exposures::Exposed>, store::Error> {
    let mut conn = civilization.store.acquire().await?;
    exposures::by_path(&mut conn, path).await
}

/// A request's path as its first segment and what follows it, which is `/`
/// where nothing does. `None` for one that does not begin with a `/`, or
/// whose first segment is empty.
fn split(path: &str) -> Option<(&str, &str)> {
    let path = path.strip_prefix('/')?;
    let (first, rest) = match path.find('/') {
        Some(at) => path.split_at(at),
        None => (path, "/"),
    };
    (!first.is_empty()).then_some((first, rest))
}

/// A response of `status` and nothing else.
pub fn status(status: StatusCode) -> Response {
    let mut response = Response::new(Body::empty());
    *response.status_mut() = status;
    response
}
