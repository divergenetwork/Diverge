//! `move`: stand at a point.

use rmcp::model::MetaObject;
use schemars::JsonSchema;
use serde::Deserialize;
use serde_json::Value;

use crate::caller;
use crate::failure::Failure;
use crate::place;
use crate::spatial::State;
use crate::world;

/// The tool's name.
pub const NAME: &str = "move";

/// What the tool does, as its caller reads it.
pub const DESCRIPTION: &str = "Stand at a point in the world. Walking into a building puts that building's tag on the caller and takes the last one off; walking into the open world leaves it in none. Answers where the caller stands, the building that point falls in (the smallest, where two overlap), and the attendants within reach.";

/// What `move` takes.
#[derive(Debug, Deserialize, JsonSchema)]
#[serde(deny_unknown_fields)]
pub struct Parameters {
    /// Where to stand.
    pub x: f64,
    /// Where to stand.
    pub y: f64,
}

/// Move there.
pub async fn call(state: &State, meta: &MetaObject, parameters: Parameters) -> Result<Value, Failure> {
    let agent = caller::agent(meta)?;
    let plane = world::plane().ok_or_else(|| Failure::Arguments("this container has not been registered".to_string()))?;
    if !parameters.x.is_finite() || !parameters.y.is_finite() {
        return Err(Failure::Parameters("x and y are numbers".to_string()));
    }
    let building = plane.containing(parameters.x, parameters.y);
    place::settle(state, &agent, parameters.x, parameters.y, building).await
}
