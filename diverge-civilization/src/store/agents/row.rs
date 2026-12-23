//! Reading an agent off a row.

use std::collections::BTreeMap;

use chrono::{DateTime, Utc};
use diverge_sdk::civilization::creator::Creator;
use diverge_sdk::civilization::endpoints::agents::create::client::request::{FuseMount, VolumeMount};
use diverge_sdk::civilization::endpoints::agents::edit::client::request::{Here, Listing};
use diverge_sdk::civilization::reference;
use diverge_sdk::civilization::agent_log::Identity;
use diverge_sdk::shared::permission::Grant;
use sqlx::Row as _;
use sqlx::postgres::PgRow;
use sqlx::types::Json;

use super::Agent;
use crate::store::{AgentId, Error};

/// The columns every agent query selects, and the tools it has, read
/// off its holds and the tools that exist rather than kept twice: the
/// tool templates its last registration declared, each once, in the
/// order it first had them; and the tools its record lists, each as
/// its row says where it is.
pub(super) const SELECT: &str = "SELECT id, template, index, name, provider, volume_mounts, fuse_file_mounts, fuse_directory_mounts, permissions, \
     last_provider, last_deployed, last_active, tags, created, creator, \
     ARRAY(SELECT t.template FROM diverge.tools_holds a JOIN diverge.tools t ON t.id = a.tool \
           WHERE a.agent = diverge.agents.id AND a.declared IS NOT NULL GROUP BY t.template ORDER BY min(a.seq)) AS dependencies, \
     COALESCE((SELECT jsonb_agg(jsonb_build_object('template', t.template, 'civilization', t.civilization, 'route', to_jsonb(t.route)) ORDER BY a.seq) \
           FROM diverge.tools_holds a JOIN diverge.tools t ON t.id = a.tool \
           WHERE a.agent = diverge.agents.id AND a.listed), '[]'::jsonb) AS listed \
     FROM diverge.agents";

/// One tool an agent's record lists, as [`SELECT`] reads it off the
/// tool's row: its template, and where it is — `civilization` null for a
/// tool of this civilization.
#[derive(serde::Deserialize)]
struct Listed {
    template: String,
    civilization: Option<i64>,
    route: Vec<i64>,
}

/// The order: oldest first.
pub(super) const ORDER: &str = "ORDER BY created, id";

/// The agent a row of [`SELECT`] holds.
pub(super) fn agent(row: &PgRow) -> Result<Agent, Error> {
    let index: i64 = row.try_get("index")?;
    let provider: Option<Json<Identity>> = row.try_get("provider")?;
    let Json(volume_mounts): Json<Vec<VolumeMount>> = row.try_get("volume_mounts")?;
    let Json(fuse_file_mounts): Json<Vec<FuseMount>> = row.try_get("fuse_file_mounts")?;
    let Json(fuse_directory_mounts): Json<Vec<FuseMount>> = row.try_get("fuse_directory_mounts")?;
    let Json(permissions): Json<Vec<Grant>> = row.try_get("permissions")?;
    let last_provider: Option<Json<Identity>> = row.try_get("last_provider")?;
    let Json(creator): Json<Creator> = row.try_get("creator")?;
    let created: DateTime<Utc> = row.try_get("created")?;
    let Json(listed): Json<Vec<Listed>> = row.try_get("listed")?;
    let tools: BTreeMap<String, Listing> = listed
        .into_iter()
        .map(|listed| {
            let listing = match listed.civilization {
                None => Listing::Here(Here {}),
                Some(civilization) => Listing::Remote(reference::Remote {
                    civilization: crate::store::civilizations::from_column(civilization),
                    route: listed.route.into_iter().map(crate::store::civilizations::from_column).collect(),
                }),
            };
            (listed.template, listing)
        })
        .collect();
    Ok(Agent {
        id: AgentId(row.try_get("id")?),
        template: row.try_get("template")?,
        index: u64::try_from(index).unwrap_or(0),
        name: row.try_get("name")?,
        provider: provider.map(|Json(provider)| provider),
        volume_mounts,
        fuse_file_mounts,
        fuse_directory_mounts,
        permissions,
        last_provider: last_provider.map(|Json(identity)| identity),
        last_deployed: row.try_get("last_deployed")?,
        last_active: row.try_get("last_active")?,
        tags: row.try_get("tags")?,
        created,
        creator,
        dependencies: row.try_get("dependencies")?,
        tools,
    })
}
