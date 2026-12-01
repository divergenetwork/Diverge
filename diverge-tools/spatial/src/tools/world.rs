//! `world`: the plane, and everyone's place in it.

use rmcp::model::MetaObject;
use schemars::JsonSchema;
use serde::Deserialize;
use serde_json::{Value, json};

use crate::failure::Failure;
use crate::spatial::State;
use crate::store::positions;
use crate::world;

/// The most moves one answer carries, whatever the call asks for.
const MOST_MOVES: u32 = 500;

/// The tool's name.
pub const NAME: &str = "world";

/// What the tool does, as its caller reads it.
pub const DESCRIPTION: &str = "The whole plane: every building with its box, kind and attendants; every agent's place, with the building it stands in; and the most recent changes of place, newest first. Read-only, and answered to any caller: a place that cannot be looked at is not a world.";

/// What `world` takes.
#[derive(Debug, Deserialize, JsonSchema)]
#[serde(deny_unknown_fields)]
pub struct Parameters {
    /// How many recent changes of place to carry, at most 500. Absent,
    /// 50.
    #[serde(default)]
    pub moves: Option<u32>,
}

/// The plane, as it stands.
pub async fn call(state: &State, _meta: &MetaObject, parameters: Parameters) -> Result<Value, Failure> {
    let plane = world::plane().ok_or_else(|| Failure::Arguments("this container has not been registered".to_string()))?;
    let pool = state.store.pool(&state.client).await?;
    let moves = parameters.moves.unwrap_or(50).min(MOST_MOVES) as i64;
    Ok(json!({
        "tag_prefix": plane.tag_prefix,
        "buildings": plane.buildings,
        "positions": positions::all(pool).await?,
        "moves": positions::recent(pool, moves).await?,
    }))
}
