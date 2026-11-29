//! What the spatial tool takes as its arguments: the plane.
//!
//! The plane is the template's, not the container's: two agents that
//! declare this template stand in one world, and the world is the
//! arguments they were both registered with. Its shape follows
//! `spatial_core`'s tables — a building is an axis-aligned box with a
//! kind, an attendant stands in one with an interaction radius, and a
//! catalog item is a capability an attendant offers to a role — so a
//! deployment written against that schema reads across without a
//! translation table.

use serde::{Deserialize, Serialize};

/// The arguments a spatial tool is made with.
///
/// Nothing here is a position: where an agent stands is runtime state,
/// kept in the tool's database, and the same plane serves every agent
/// that declares it.
#[derive(Debug, Clone, PartialEq, Serialize, Deserialize, schemars::JsonSchema)]
#[serde(deny_unknown_fields)]
pub struct Arguments {
    /// The buildings of the world, at least one. A point in more than
    /// one of them belongs to the smallest: the most specific zone
    /// wins, as a nested area should.
    pub buildings: Vec<Building>,
    /// What a position tag begins with, `at:` unless the template says
    /// otherwise. A tag is a convention a template may assume, and
    /// this is where the convention is stated: every building is
    /// tagged `<tag_prefix><slug>`, and the tool declares that exact
    /// set as the only tags it may put on or take off.
    #[serde(default = "default_tag_prefix")]
    pub tag_prefix: String,
}

/// The prefix a position tag carries unless the arguments say another.
fn default_tag_prefix() -> String {
    "at:".to_string()
}

/// One building: an operational zone in two dimensions, an
/// axis-aligned box, and what stands in it.
#[derive(Debug, Clone, PartialEq, Serialize, Deserialize, schemars::JsonSchema)]
#[serde(deny_unknown_fields)]
pub struct Building {
    /// Its name, and the half of its tag: lowercase letters, digits and
    /// single `-` between them, at most 48 characters. `nexus-inference-alpha`
    /// is tagged `at:nexus-inference-alpha`.
    pub slug: String,
    /// What kind of service the zone is.
    pub kind: ServiceKind,
    /// The corner with the smaller coordinates: `[x, y]`.
    pub min: [f64; 2],
    /// The corner with the larger coordinates: `[x, y]`.
    pub max: [f64; 2],
    /// What stands in the building, if anything. Absent, none.
    #[serde(default)]
    pub attendants: Vec<Attendant>,
}

/// What a building is for, as `spatial_core` names it.
#[derive(Debug, Clone, Copy, PartialEq, Eq, Serialize, Deserialize, schemars::JsonSchema)]
#[serde(rename_all = "snake_case")]
pub enum ServiceKind {
    /// Where work runs.
    ComputeCluster,
    /// Where a model answers.
    InferenceGateway,
    /// Where what is remembered is kept.
    VectorMemory,
    /// Where what is kept as evidence is kept.
    ArtifactVault,
    /// Where what happened is watched.
    TelemetryHub,
    /// Where what is permitted is decided.
    PolicyEngine,
}

/// One attendant: an endpoint that stands at a point and answers those
/// near it.
#[derive(Debug, Clone, PartialEq, Serialize, Deserialize, schemars::JsonSchema)]
#[serde(deny_unknown_fields)]
pub struct Attendant {
    /// The name a person reads on the plate.
    pub name: String,
    /// The role it holds in the world, from the world's own vocabulary:
    /// `observer`, `agent`, `architect`, `coordinator`, `supervisor`.
    /// Carried, not judged here.
    pub role: String,
    /// Where it stands: `[x, y]`, inside its building.
    pub at: [f64; 2],
    /// How near a caller must be for the attendant to answer it.
    pub radius: f64,
    /// The capabilities it offers, if any. Absent, none.
    #[serde(default)]
    pub catalog: Vec<CatalogItem>,
}

/// One capability an attendant offers, to those whose role reaches it.
#[derive(Debug, Clone, PartialEq, Serialize, Deserialize, schemars::JsonSchema)]
#[serde(deny_unknown_fields)]
pub struct CatalogItem {
    /// Its name: lowercase letters, digits and single `-` between them.
    pub slug: String,
    /// What kind of capability it is.
    pub kind: CatalogItemKind,
    /// The role that may use it, from the world's own vocabulary.
    pub role: String,
    /// Where it is served: the endpoint a caller would reach, in
    /// whatever naming the deployment uses (`objective://…`,
    /// `mcp://…`, a tool's MCP method). Carried, not dialled here.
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
