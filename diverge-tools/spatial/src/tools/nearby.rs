//! `nearby`: who and what is within reach.

use rmcp::model::MetaObject;
use schemars::JsonSchema;
use serde::Deserialize;
use serde_json::{Value, json};

use crate::caller;
use crate::failure::Failure;
use crate::spatial::State;
use crate::store::positions;
use crate::world;

/// The default radius, when the call names none.
const DEFAULT_RADIUS: f64 = 25.0;

/// The tool's name.
pub const NAME: &str = "nearby";

/// What the tool does, as its caller reads it.
pub const DESCRIPTION: &str = "What stands within reach of the caller: the attendants inside their interaction radius, and the other agents within the same distance. `radius` overrides the distance; it never widens an attendant's own radius. Answers no one for a caller that stands nowhere: `enter` or `move` first.";

/// What `nearby` takes.
#[derive(Debug, Deserialize, JsonSchema)]
#[serde(deny_unknown_fields)]
pub struct Parameters {
    /// How far to look, in the world's own units. Absent, 25.
    #[serde(default)]
    pub radius: Option<f64>,
}

/// What is near the caller.
pub async fn call(state: &State, meta: &MetaObject, parameters: Parameters) -> Result<Value, Failure> {
    let agent = caller::agent(meta)?;
    let plane = world::plane().ok_or_else(|| Failure::Arguments("this container has not been registered".to_string()))?;
    let pool = state.store.pool(&state.client).await?;
    let place = positions::one(pool, &agent.key()).await?.ok_or(Failure::Unplaced)?;
    let radius = parameters.radius.unwrap_or(DEFAULT_RADIUS);
    if !radius.is_finite() || radius <= 0.0 {
        return Err(Failure::Parameters("`radius` is a number greater than zero".to_string()));
    }

    let attendants: Vec<Value> = plane
        .attendants_near(place.x, place.y)
        .into_iter()
        .filter(|(_, attendant)| world::distance(attendant.at, [place.x, place.y]) <= radius)
        .map(|(building, attendant)| {
            json!({
                "building": building.slug,
                "name": attendant.name,
                "role": attendant.role,
                "at": attendant.at,
                "distance": world::distance(attendant.at, [place.x, place.y]),
                "catalog": attendant.catalog,
            })
        })
        .collect();

    let near: Vec<Value> = positions::all(pool)
        .await?
        .into_iter()
        .filter(|other| other.agent != agent.key())
        .filter_map(|other| {
            let distance = world::distance([other.x, other.y], [place.x, place.y]);
            (distance <= radius).then(|| {
                json!({
                    "agent": other.agent,
                    "name": other.name,
                    "x": other.x,
                    "y": other.y,
                    "building": other.building,
                    "distance": distance,
                })
            })
        })
        .collect();

    Ok(json!({
        "agent": agent.key(),
        "x": place.x,
        "y": place.y,
        "building": place.building,
        "radius": radius,
        "attendants": attendants,
        "agents": near,
    }))
}
