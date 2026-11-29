//! `enter`: stand in a building.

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
pub const NAME: &str = "enter";

/// What the tool does, as its caller reads it.
pub const DESCRIPTION: &str = "Stand in a building, by its slug. The caller lands at the building's attendant, or in its middle where none stands there, and the daemon is given the tag that says so: `<prefix><slug>`. Answers where the caller stands, the building, and the attendants within reach.";

/// What `enter` takes.
#[derive(Debug, Deserialize, JsonSchema)]
#[serde(deny_unknown_fields)]
pub struct Parameters {
    /// The building's slug, as `world` lists it.
    pub building: String,
}

/// Enter the building.
pub async fn call(state: &State, meta: &MetaObject, parameters: Parameters) -> Result<Value, Failure> {
    let agent = caller::agent(meta)?;
    let plane = world::plane().ok_or_else(|| Failure::Arguments("this container has not been registered".to_string()))?;
    let building = plane
        .building(&parameters.building)
        .ok_or_else(|| Failure::NoBuilding { slug: parameters.building.clone(), known: plane.slugs() })?;
    let [x, y] = plane.landing(building);
    place::settle(state, &agent, x, y, Some(building)).await
}
