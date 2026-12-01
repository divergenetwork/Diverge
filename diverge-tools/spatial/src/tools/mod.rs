//! The five tools: enter, leave, move, nearby, world.
//!
//! Four of them change a place and need a caller that is an agent of
//! this daemon's; `world` reads and answers anyone, because a place
//! that cannot be looked at is not a world.

mod enter;
mod leave;
mod nearby;
mod shift;
mod world;

use std::sync::Arc;

use rmcp::model::{JsonObject, MetaObject, Tool};
use schemars::JsonSchema;
use serde::de::DeserializeOwned;
use serde_json::Value;

use crate::failure::Failure;
use crate::spatial::State;

/// Every tool's name, in the order they are listed.
pub const NAMES: [&str; 5] = [enter::NAME, leave::NAME, shift::NAME, nearby::NAME, world::NAME];

/// Every tool, as `tools/list` states them.
pub fn all() -> Vec<Tool> {
    vec![
        tool::<enter::Parameters>(enter::NAME, enter::DESCRIPTION),
        tool::<leave::Parameters>(leave::NAME, leave::DESCRIPTION),
        tool::<shift::Parameters>(shift::NAME, shift::DESCRIPTION),
        tool::<nearby::Parameters>(nearby::NAME, nearby::DESCRIPTION),
        tool::<world::Parameters>(world::NAME, world::DESCRIPTION),
    ]
}

/// Call the tool `name` with `arguments`, as the caller the daemon
/// attested on `meta`; its structured answer.
pub async fn call(name: &str, state: &State, meta: &MetaObject, arguments: JsonObject) -> Result<Value, Failure> {
    match name {
        enter::NAME => enter::call(state, meta, parameters(arguments)?).await,
        leave::NAME => leave::call(state, meta, parameters(arguments)?).await,
        shift::NAME => shift::call(state, meta, parameters(arguments)?).await,
        nearby::NAME => nearby::call(state, meta, parameters(arguments)?).await,
        world::NAME => world::call(state, meta, parameters(arguments)?).await,
        _ => Err(Failure::Parameters(format!("no tool named {name}"))),
    }
}

/// A tool, its input schema the JSON Schema of its parameters.
fn tool<P: JsonSchema>(name: &'static str, description: &'static str) -> Tool {
    let schema = serde_json::to_value(schemars::schema_for!(P)).ok().and_then(|value| value.as_object().cloned()).unwrap_or_default();
    Tool::new(name, description, Arc::new(schema))
}

/// The call's arguments, read as the tool's parameters.
fn parameters<P: DeserializeOwned>(arguments: JsonObject) -> Result<P, Failure> {
    serde_json::from_value(Value::Object(arguments)).map_err(|error| Failure::Parameters(error.to_string()))
}
