//! `leave`: stand in the open world.

use rmcp::model::MetaObject;
use schemars::JsonSchema;
use serde::Deserialize;
use serde_json::Value;

use crate::caller;
use crate::failure::Failure;
use crate::place;
use crate::spatial::State;

/// The tool's name.
pub const NAME: &str = "leave";

/// What the tool does, as its caller reads it.
pub const DESCRIPTION: &str = "Leave the building the caller stands in, if any. The position tag comes off the daemon and the caller stays at the point it last stood, in the open world. Answers where it stands and that it is in no building.";

/// What `leave` takes: nothing.
#[derive(Debug, Deserialize, JsonSchema)]
#[serde(deny_unknown_fields)]
pub struct Parameters {}

/// Leave the building.
pub async fn call(state: &State, meta: &MetaObject, _parameters: Parameters) -> Result<Value, Failure> {
    let agent = caller::agent(meta)?;
    place::unsettle(state, &agent).await
}
