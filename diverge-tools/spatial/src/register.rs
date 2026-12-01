//! `POST /register`: the plane, once, and the one grant the tool asks
//! for.

use axum::Json;
use axum::http::StatusCode;
use diverge_sdk::container_proxy::inside::register;
use diverge_sdk::container_proxy::inside::register::response::Response;
use diverge_sdk::shared::permission::Grant;
use serde_json::{Value, json};

use crate::arguments::Arguments;
use crate::{world, world::Plane};

/// `POST /register`: arguments that are not a plane are `400`; a
/// second registration, whatever it carries, is `409`; otherwise `200`
/// with the one thing the tool declares — a tagging grant over agents,
/// reaching the agents attached to the tool, touching exactly the
/// plane's tags and no others.
///
/// # `"attached"` is the reach, and the tags are the bound
///
/// A tagging grant's `within` takes every reach an ordinary grant
/// over agents does, `"attached"` among them: the agents whose latest
/// registration declares this tool, which are exactly the agents that
/// can call it. So this tool may put `at:nexus-inference-alpha` on an
/// agent that stands on the plane and take it off, it may touch no
/// agent that does not declare the plane, and it may touch no other
/// tag, ever. The tags are the plane's own, named in the arguments,
/// so the declaration is as narrow as the world the template states.
pub async fn register(Json(request): Json<register::request::Request>) -> Result<(StatusCode, Json<Response>), (StatusCode, Json<Value>)> {
    let arguments: Arguments = match serde_json::from_value(request.arguments) {
        Ok(arguments) => arguments,
        Err(error) => return Err((StatusCode::BAD_REQUEST, Json(json!({ "kind": "arguments", "error": error.to_string() })))),
    };
    let plane = match world::register(&arguments) {
        Ok(plane) => plane,
        Err(world::RegisterError::Invalid(error)) => return Err((StatusCode::BAD_REQUEST, Json(json!({ "kind": "arguments", "error": error })))),
        Err(world::RegisterError::Already) => return Err((StatusCode::CONFLICT, Json(json!({ "kind": "registered", "error": "the spatial plane is registered, and it never changes" })))),
    };
    let permissions = match permissions(plane) {
        Ok(permissions) => permissions,
        Err(error) => return Err((StatusCode::INTERNAL_SERVER_ERROR, Json(json!({ "kind": "permissions", "error": error })))),
    };
    Ok((StatusCode::OK, Json(Response { dependencies: Vec::new(), permissions })))
}

/// The one grant: tagging the agents attached to the tool, with the
/// plane's tags.
fn permissions(plane: &Plane) -> Result<Vec<Grant>, String> {
    let value = json!([{
        "agents": {
            "actions": ["tag", "untag"],
            "within": "attached",
            "tags": plane.tags(),
        }
    }]);
    serde_json::from_value(value).map_err(|error| format!("the declaration does not decode: {error}"))
}
