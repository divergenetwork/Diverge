//! What the steward takes as its arguments: the plane it draws, and the
//! tags it may speak to.
//!
//! The same shape the plane tool takes — buildings, attendants, a tag
//! prefix — because a person's page and an agent's world must agree on
//! what a place is called. Positions are not here: they are the tags on
//! the agents, read from the daemon every time the page asks.

use serde::{Deserialize, Serialize};

/// The arguments a steward is made with.
#[derive(Debug, Clone, PartialEq, Serialize, Deserialize, schemars::JsonSchema)]
#[serde(deny_unknown_fields)]
pub struct Arguments {
    /// The buildings of the world, at least one.
    pub buildings: Vec<Building>,
    /// What a position tag begins with, `at:` unless the template says
    /// otherwise: every building is `<tag_prefix><slug>`.
    #[serde(default = "default_tag_prefix")]
    pub tag_prefix: String,
}

/// The prefix a position tag carries unless the arguments say another.
fn default_tag_prefix() -> String {
    "at:".to_string()
}

/// One building: an axis-aligned box in two dimensions.
#[derive(Debug, Clone, PartialEq, Serialize, Deserialize, schemars::JsonSchema)]
#[serde(deny_unknown_fields)]
pub struct Building {
    /// Its name, and the half of its tag: lowercase letters, digits and
    /// single `-` between them, at most 48 characters.
    pub slug: String,
    /// What kind of service the zone is.
    pub kind: ServiceKind,
    /// The corner with the smaller coordinates.
    pub min: [f64; 2],
    /// The corner with the larger coordinates.
    pub max: [f64; 2],
    /// What stands in the building, if anything.
    #[serde(default)]
    pub attendants: Vec<Attendant>,
}

/// What a building is for.
#[derive(Debug, Clone, Copy, PartialEq, Eq, Serialize, Deserialize, schemars::JsonSchema)]
#[serde(rename_all = "snake_case")]
pub enum ServiceKind {
    /// Where work runs.
    ComputeCluster,
    /// Where a model answers.
    InferenceGateway,
    /// Where what is remembered is kept.
    VectorMemory,
    /// Where evidence is kept.
    ArtifactVault,
    /// Where what happened is watched.
    TelemetryHub,
    /// Where what is permitted is decided.
    PolicyEngine,
}

/// One attendant: an endpoint that stands at a point.
#[derive(Debug, Clone, PartialEq, Serialize, Deserialize, schemars::JsonSchema)]
#[serde(deny_unknown_fields)]
pub struct Attendant {
    /// The name a person reads on the plate.
    pub name: String,
    /// The role it holds in the world.
    pub role: String,
    /// Where it stands, inside its building.
    pub at: [f64; 2],
    /// How near a caller must be for it to answer.
    pub radius: f64,
    /// What it offers, as the plane tool carries it. The page shows the
    /// name and role; the endpoint is carried, not dialled, so that one
    /// plane document serves the agent's tool and this one verbatim.
    #[serde(default)]
    pub catalog: Vec<CatalogItem>,
}

/// One thing an attendant offers.
#[derive(Debug, Clone, PartialEq, Serialize, Deserialize, schemars::JsonSchema)]
#[serde(deny_unknown_fields)]
pub struct CatalogItem {
    /// Its name: lowercase letters, digits and single `-` between them.
    pub slug: String,
    /// What kind of capability it is.
    pub kind: CatalogItemKind,
    /// The role that may use it, from the world's own vocabulary.
    pub role: String,
    /// Where it is served, in whatever naming the deployment uses.
    pub endpoint: String,
}

/// What a catalog item is, as `spatial_core` names it.
#[derive(Debug, Clone, Copy, PartialEq, Eq, Serialize, Deserialize, schemars::JsonSchema)]
#[serde(rename_all = "snake_case")]
pub enum CatalogItemKind {
    /// A read-only projection.
    View,
    /// A multi-step mutation of state.
    Procedure,
    /// A stateless deterministic call.
    Function,
    /// A long-running sandboxed task.
    WorkerTask,
}
