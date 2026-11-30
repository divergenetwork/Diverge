//! The two doors: the page beneath `/frontend`, and the plain JSON
//! beneath `/api`.
//!
//! Both are a person's. The daemon stamps `diverge.network` on every
//! request with the caller as JSON; a stamp that is not a client's is
//! `403`, as `chat`'s frontend does, because a place is something a
//! person looks at and speaks into — an agent has the plane's own tools
//! for its side.

use axum::Router;
use axum::extract::State;
use axum::http::{HeaderMap, StatusCode};
use axum::response::{Html, IntoResponse, Redirect, Response};
use axum::routing::{get, post};
use serde::Deserialize;
use serde_json::{Value, json};

use crate::caller;
use crate::daemon;
use crate::steward::Steward;
use crate::plane as world;

/// The page, whole.
const PAGE: &str = include_str!("page.html");

/// The routes: the page, the world, the speaking.
pub fn routes(steward: Steward) -> Router {
    Router::new()
        .route("/frontend", get(|| async { Redirect::permanent("/frontend/") }))
        .route("/frontend/", get(page))
        .route("/api/world", get(plane))
        .route("/api/announce", post(announce))
        .with_state(steward)
}

/// A refusal: `403` with the reason, for a caller that is not a person.
fn refused(why: String) -> Response {
    (StatusCode::FORBIDDEN, axum::Json(json!({ "error": why }))).into_response()
}

/// A failure of the program's own: `500` with the reason.
fn failed(why: String) -> Response {
    (StatusCode::INTERNAL_SERVER_ERROR, axum::Json(json!({ "error": why }))).into_response()
}

/// `GET /frontend/`: the page.
async fn page(headers: HeaderMap) -> Response {
    match caller::person(&headers) {
        Ok(_) => Html(PAGE).into_response(),
        Err(why) => refused(why),
    }
}

/// `GET /api/world`: the plane, and who stands in each building.
async fn plane(State(steward): State<Steward>, headers: HeaderMap) -> Response {
    if let Err(why) = caller::person(&headers) {
        return refused(why);
    }
    let Some(world) = world::plane() else {
        return failed("the steward has not been registered".to_string());
    };
    let agents = match daemon::agents(steward.daemon(), steward.client()).await {
        Ok(agents) => agents,
        Err(failure) => return failed(failure.to_string()),
    };
    let rooms: Vec<Value> = world
        .buildings
        .iter()
        .map(|building| {
            let tag = world.tag(&building.slug);
            let inside: Vec<&daemon::Who> = agents.iter().filter(|agent| agent.tags.iter().any(|held| held == &tag)).collect();
            json!({
                "slug": building.slug,
                "kind": building.kind,
                "min": building.min,
                "max": building.max,
                "attendants": building.attendants,
                "tag": tag,
                "agents": inside,
            })
        })
        .collect();
    axum::Json(json!({
        "you": caller::subject(&headers),
        "tag_prefix": world.tag_prefix,
        "rooms": rooms,
        "elsewhere": elsewhere(&agents, world),
    }))
    .into_response()
}

/// The agents standing nowhere: no tag of the plane's among theirs.
fn elsewhere<'a>(agents: &'a [daemon::Who], world: &world::Plane) -> Vec<&'a daemon::Who> {
    let tags = world.tags();
    agents.iter().filter(|agent| !agent.tags.iter().any(|tag| tags.contains(tag))).collect()
}

/// What `POST /api/announce` takes.
#[derive(Debug, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Speak {
    /// The building to speak into, by slug.
    pub building: String,
    /// What to say.
    pub text: String,
}

/// `POST /api/announce`: one message to each agent standing in one
/// building, and what the daemon said to each.
///
/// The tool asks for every one of them; the daemon answers `delivered`
/// for the ones its grant reaches and `forbidden` for any it does not.
/// Since the guests listed are the tagged ones, a `forbidden` here is a
/// real answer about a real agent — not a filter the program applied.
async fn announce(State(steward): State<Steward>, headers: HeaderMap, axum::Json(speak): axum::Json<Speak>) -> Response {
    if let Err(why) = caller::person(&headers) {
        return refused(why);
    }
    let Some(world) = world::plane() else {
        return failed("the steward has not been registered".to_string());
    };
    if speak.text.trim().is_empty() {
        return (StatusCode::BAD_REQUEST, axum::Json(json!({ "error": "`text` is not empty" }))).into_response();
    }
    let Some(building) = world.building(&speak.building) else {
        return (
            StatusCode::NOT_FOUND,
            axum::Json(json!({ "error": format!("there is no building {:?}; the buildings are {}", speak.building, world.slugs().join(", ")) })),
        )
            .into_response();
    };
    let tag = world.tag(&building.slug);
    let agents = match daemon::agents(steward.daemon(), steward.client()).await {
        Ok(agents) => agents,
        Err(failure) => return failed(failure.to_string()),
    };
    let mut spoken = Vec::new();
    for agent in agents.iter().filter(|agent| agent.tags.iter().any(|held| held == &tag)) {
        let answer = daemon::send(steward.daemon(), steward.client(), &agent.template, agent.index, &speak.text).await;
        spoken.push(match answer {
            Ok(answer) => json!({ "agent": agent.name, "answer": answer }),
            Err(failure) => json!({ "agent": agent.name, "answer": { "failed": failure.to_string() } }),
        });
    }
    axum::Json(json!({
        "building": building.slug,
        "tag": tag,
        "spoken": spoken,
    }))
    .into_response()
}
