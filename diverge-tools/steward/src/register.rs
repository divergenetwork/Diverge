//! `POST /register`: the plane, once, and the two grants the page needs.

use axum::Json;
use axum::http::StatusCode;
use diverge_sdk::container_proxy::inside::register;
use diverge_sdk::container_proxy::inside::register::response::Response;
use diverge_sdk::shared::permission::Grant;
use serde_json::{Value, json};

use crate::arguments::Arguments;
use crate::{plane, plane::Plane};

/// `POST /register`: arguments that are not a plane are `400`; a second
/// registration is `409`; otherwise `200` with two grants.
///
/// # The two grants, and why each
///
/// - **`agents: list`, `within: "any"`** — the page must show everyone,
///   and a list is the only door to the tags that say where they are.
/// - **`agents: message`, `within: {"any_tags": [the plane's tags]}`** —
///   the page may speak to anyone standing in any of the plane's rooms,
///   and nowhere else. `any_tags`, not `all_tags`: an agent carries one
///   place, so a test that wanted every tag would reach nobody on a
///   plane of two buildings. The daemon bounds the reach to the plane;
///   the program bounds each message to one room. Narrowing further — one
///   room and no other — takes one announcer per room, whose whole
///   argument is that room's tag.
pub async fn register(Json(request): Json<register::request::Request>) -> Result<(StatusCode, Json<Response>), (StatusCode, Json<Value>)> {
    let arguments: Arguments = match serde_json::from_value(request.arguments) {
        Ok(arguments) => arguments,
        Err(error) => return Err((StatusCode::BAD_REQUEST, Json(json!({ "kind": "arguments", "error": error.to_string() })))),
    };
    let plane = match plane::register(&arguments) {
        Ok(plane) => plane,
        Err(plane::RegisterError::Invalid(error)) => return Err((StatusCode::BAD_REQUEST, Json(json!({ "kind": "arguments", "error": error })))),
        Err(plane::RegisterError::Already) => return Err((StatusCode::CONFLICT, Json(json!({ "kind": "registered", "error": "the steward's plane is registered, and it never changes" })))),
    };
    let permissions = match permissions(plane) {
        Ok(permissions) => permissions,
        Err(error) => return Err((StatusCode::INTERNAL_SERVER_ERROR, Json(json!({ "kind": "permissions", "error": error })))),
    };
    Ok((StatusCode::OK, Json(Response { dependencies: Vec::new(), permissions })))
}

/// The two grants: see the whole plane, speak into a room.
fn permissions(plane: &Plane) -> Result<Vec<Grant>, String> {
    let value = json!([
        { "agents": { "actions": ["list"], "within": "any" } },
        { "agents": { "actions": ["message"], "within": { "any_tags": plane.tags() } } },
    ]);
    serde_json::from_value(value).map_err(|error| format!("the declaration does not decode: {error}"))
}
