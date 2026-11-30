//! The one tool.

mod announce;

use std::sync::Arc;

use rmcp::model::{JsonObject, MetaObject, Tool};
use schemars::JsonSchema;
use serde::de::DeserializeOwned;
use serde_json::Value;

use crate::failure::Failure;
use crate::announcer::State;

/// Every tool's name, in the order they are listed.
pub const NAMES: [&str; 1] = [announce::NAME];

/// Every tool, as `tools/list` states it.
pub fn all() -> Vec<Tool> {
    vec![tool::<announce::Parameters>(announce::NAME, announce::DESCRIPTION)]
}

/// Call the tool `name` with `arguments`; its structured answer.
pub async fn call(name: &str, state: &State, meta: &MetaObject, arguments: JsonObject) -> Result<Value, Failure> {
    match name {
        announce::NAME => announce::call(state, meta, parameters(arguments)?).await,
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
