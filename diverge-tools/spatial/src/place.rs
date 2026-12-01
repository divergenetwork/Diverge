//! Settling a place: the tag on the daemon, then the row here.
//!
//! One order, and it is the one that cannot say two things: the tag
//! goes on before the database records where the agent is, and the old
//! tag comes off after the new one is on. A failure to put the new tag
//! leaves the world as it was and records nothing; a failure to take
//! the old one off is reported, because the agent then holds two
//! places and only a person can say which it is in.

use serde_json::{Value, json};

use crate::arguments::Building;
use crate::caller::AgentRef;
use crate::failure::Failure;
use crate::spatial::State;
use crate::store::positions;
use crate::{tags, world};

/// Put the agent at a point, in the building that point falls in (if
/// any), and answer what it can see from there.
pub async fn settle(state: &State, agent: &AgentRef, x: f64, y: f64, building: Option<&Building>) -> Result<Value, Failure> {
    let plane = world::plane().ok_or_else(|| Failure::Arguments("this container has not been registered".to_string()))?;
    let pool = state.store.pool(&state.client).await?;
    let before = positions::one(pool, &agent.key()).await?;
    let wanted = building.map(|building| building.slug.clone());
    let mut warning: Option<String> = None;

    if before.as_ref().and_then(|before| before.building.clone()) != wanted {
        // The new tag first: a put that fails leaves the world as it
        // was, and nothing is recorded.
        if let Some(slug) = &wanted {
            tags::put(&state.daemon, &state.client, agent, &[plane.tag(slug)]).await?;
        }
        // Then the old one off. A failure here is said, not hidden: the
        // agent holds two tags until a person takes one off.
        if let Some(old) = before.as_ref().and_then(|before| before.building.clone()) {
            let tag = plane.tag(&old);
            if let Err(error) = tags::take(&state.daemon, &state.client, agent, &[tag.clone()]).await {
                warning = Some(format!("{error}; the agent still carries {tag:?} as well"));
            }
        }
    }

    positions::place(pool, &agent.key(), &agent.label(), x, y, wanted.as_deref()).await?;
    answer(plane, agent, x, y, wanted.as_deref(), warning)
}

/// What a placed caller sees: its place, the building it is in, and
/// what stands near it.
pub fn answer(plane: &world::Plane, agent: &AgentRef, x: f64, y: f64, building: Option<&str>, warning: Option<String>) -> Result<Value, Failure> {
    let place = building.and_then(|slug| plane.building(slug));
    let near: Vec<Value> = plane
        .attendants_near(x, y)
        .into_iter()
        .map(|(building, attendant)| {
            json!({
                "building": building.slug,
                "name": attendant.name,
                "role": attendant.role,
                "at": attendant.at,
                "radius": attendant.radius,
                "catalog": attendant.catalog,
            })
        })
        .collect();
    let mut answer = json!({
        "agent": agent.key(),
        "name": agent.label(),
        "x": x,
        "y": y,
        "building": place.map(|place| json!({
            "slug": place.slug,
            "kind": place.kind,
            "min": place.min,
            "max": place.max,
        })),
        "tag": building.map(|slug| plane.tag(slug)),
        "attendants": near,
    });
    if let Some(warning) = warning {
        answer["warning"] = Value::String(warning);
    }
    Ok(answer)
}

/// Where an agent that has asked to leave stands: in the open world, at
/// the point it last stood, with no tag.
pub async fn unsettle(state: &State, agent: &AgentRef) -> Result<Value, Failure> {
    let plane = world::plane().ok_or_else(|| Failure::Arguments("this container has not been registered".to_string()))?;
    let pool = state.store.pool(&state.client).await?;
    let before = positions::one(pool, &agent.key()).await?.ok_or(Failure::Unplaced)?;
    // The tag off first: a refusal leaves the world saying the agent is
    // still in, which is the truth, and nothing is recorded.
    if let Some(slug) = before.building.clone() {
        tags::take(&state.daemon, &state.client, agent, &[plane.tag(&slug)]).await?;
    }
    positions::unplace(pool, &agent.key(), &agent.label()).await?;
    Ok(json!({
        "agent": agent.key(),
        "name": agent.label(),
        "x": before.x,
        "y": before.y,
        "building": Value::Null,
        "tag": Value::Null,
    }))
}
