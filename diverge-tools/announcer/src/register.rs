//! `POST /register`: the tags, once, and the one grant they make.

use axum::Json;
use axum::http::StatusCode;
use diverge_sdk::container_proxy::inside::register;
use diverge_sdk::container_proxy::inside::register::response::Response;
use diverge_sdk::shared::permission::Grant;
use serde_json::{Value, json};

use crate::arguments::Arguments;

/// Whether the one registration has happened, and with which tags.
static REGISTERED: std::sync::OnceLock<Arguments> = std::sync::OnceLock::new();

/// `POST /register`: arguments that are not an announcer's are `400`;
/// a second registration is `409`; otherwise `200` with the one thing
/// the tool declares — a message grant over agents, reaching exactly
/// the agents the plane tagged.
///
/// # Why this is the gate
///
/// `{"agents": {"actions": ["message"], "within": {"any_tags": […]}}}` is
/// the whole of the tool's authority: it may send a message to an agent
/// carrying any one of those tags, and to no other agent for any reason.
/// `any_tags`, not `all_tags`: an announcer given two rooms is given
/// them so it may reach either, and a test that wanted every tag would
/// reach nobody standing in one place. The daemon judges it before the message is delivered,
/// and records the refusal. Nothing here decides.
pub async fn register(Json(request): Json<register::request::Request>) -> Result<(StatusCode, Json<Response>), (StatusCode, Json<Value>)> {
    let arguments: Arguments = match serde_json::from_value(request.arguments) {
        Ok(arguments) => arguments,
        Err(error) => return Err((StatusCode::BAD_REQUEST, Json(json!({ "kind": "arguments", "error": error.to_string() })))),
    };
    // The arguments are read before the registration is refused, so a
    // caller that got them wrong is told what it got wrong.
    if let Err(error) = arguments.checked() {
        return Err((StatusCode::BAD_REQUEST, Json(json!({ "kind": "arguments", "error": error }))));
    }
    let permissions = match permissions(&arguments) {
        Ok(permissions) => permissions,
        Err(error) => return Err((StatusCode::INTERNAL_SERVER_ERROR, Json(json!({ "kind": "permissions", "error": error })))),
    };
    if REGISTERED.set(arguments).is_err() {
        return Err((StatusCode::CONFLICT, Json(json!({ "kind": "registered", "error": "the announcer is registered, and it never changes" }))));
    }
    Ok((StatusCode::OK, Json(Response { dependencies: Vec::new(), permissions })))
}

/// The one grant: messaging agents, reaching the tags' agents only.
fn permissions(arguments: &Arguments) -> Result<Vec<Grant>, String> {
    let value = json!([{ "agents": { "actions": ["message"], "within": { "any_tags": arguments.tags } } }]);
    serde_json::from_value(value).map_err(|error| format!("the declaration does not decode: {error}"))
}

#[cfg(test)]
mod tests {
    use super::*;

    /// The declaration is one message grant, and its reach is a **union**:
    /// an announcer given two rooms may reach either, which is the whole
    /// difference between `any_tags` and `all_tags` — the latter decodes,
    /// deploys, and then refuses every agent, since an agent carries one
    /// place.
    #[test]
    fn the_declaration_is_a_message_over_any_of_the_tags() {
        let arguments = Arguments { tags: vec!["at:first".to_string(), "at:second".to_string()] };
        let declared = serde_json::to_value(permissions(&arguments).expect("the declaration decodes")).expect("the declaration is JSON");
        assert_eq!(
            declared,
            json!([{ "agents": { "actions": ["message"], "within": { "any_tags": ["at:first", "at:second"] } } }])
        );
        let grants: Vec<Grant> = serde_json::from_value(declared).expect("the daemon reads it as a grant");
        assert_eq!(grants.len(), 1);
    }
}
