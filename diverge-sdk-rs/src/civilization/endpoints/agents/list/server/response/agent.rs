//! One agent, as the civilization holds it.

use std::collections::BTreeMap;

use chrono::{DateTime, Utc};
use serde::{Deserialize, Serialize};

use crate::shared::listing::Keyed;
use crate::civilization::creator::Creator;
use crate::civilization::endpoints::agents::edit::client::request::Listing;
use crate::civilization::agent_log::Provider;
use crate::shared::permission::Grant;
use crate::civilization::endpoints::civilizations::CivilizationId;

/// One agent of the caller's: what the civilization knows of it without
/// reading its log.
///
/// Everything here the civilization holds for the agent's life, so a list
/// costs no more than the agents it names. What an agent has SAID is
/// its [`logs`](crate::civilization::endpoints::logs), read
/// separately; what it was made from is its template's, named by id,
/// and the mounts it added are its create's and its edits', and
/// neither is repeated here.
#[derive(Debug, Clone, PartialEq, Serialize, Deserialize)]
#[derive(schemars::JsonSchema)]
pub struct Agent {
    /// The name, as its create gave it, if it gave one; absent for an
    /// agent made with none, which is reached by its template and its
    /// index alone.
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub name: Option<String>,
    /// The template it was made from, by id: the hash a
    /// [`templates::create`](crate::civilization::endpoints::agents::templates::create)
    /// answered, and what a
    /// [`templates::list`](crate::civilization::endpoints::agents::templates::list)
    /// names it by.
    pub template: String,
    /// Its number among all agents the civilization ever made from
    /// that template, deleted ones included: the first made is `1`,
    /// each after is one more, and no number is given twice. The
    /// template and the index together name the agent once and for
    /// all, where a name is free again once the agent is deleted.
    pub index: u64,
    /// Who made it: the client, over an endpoint, or the agent or the
    /// tool of the client's that did so through the civilization.
    /// One [`Creator`](crate::civilization::creator::Creator), the direct
    /// maker; the maker's own maker is on the maker's list item.
    pub creator: Creator,
    /// When the create made it.
    pub created: DateTime<Utc>,
    /// Whether the agent is active now: working, a loop running in it.
    /// Whether its container is up is [`deployed`](Self::deployed).
    pub active: bool,
    /// When that last changed: the time its loop began, if one runs;
    /// the time its last loop ended, if not; absent for an agent that
    /// has never run a loop.
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub last_active: Option<DateTime<Utc>>,
    /// Whether its container is up now.
    pub deployed: bool,
    /// When that last changed: the time its container came up, if it
    /// is up; the time it last went down, if not; absent for one never
    /// deployed.
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub last_deployed: Option<DateTime<Utc>>,
    /// The provider it is deployed on, or was last; absent for an
    /// agent never deployed. See [`Provider`].
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub provider: Option<Provider>,
    /// The `logs_index` of its latest log item: how long its log is,
    /// and where a read that wants only what comes next starts.
    /// `0` for an empty log.
    pub logs_index: u64,
    /// The tools its record lists, each keyed by the id of its tool
    /// template, its value where it runs — `{}` for a tool of this
    /// civilization, or another civilization: what an
    /// [`edit`](crate::civilization::endpoints::agents::edit) gave it, as it
    /// stands. See [`Listing`]. Absent when empty. The
    /// [`tools`](crate::civilization::endpoints::tools) list reports the same
    /// from the other side.
    #[serde(default, skip_serializing_if = "BTreeMap::is_empty")]
    pub tools: BTreeMap<String, Listing>,
    /// The tool templates its LAST registration declared, by
    /// id, in the order it first declared them, each once: the tools
    /// it has as dependencies now, as
    /// [`tools`](crate::civilization::endpoints::tools)
    /// lists them from the other side. A registration
    /// replaces them whole. A template here may be among `tools` as
    /// well: the agent has that tool once. Absent when empty — an
    /// agent that never
    /// registered, or declared nothing.
    #[serde(default, skip_serializing_if = "Vec::is_empty")]
    pub dependencies: Vec<String>,
    /// What its container declared it may ask of the civilization, at its
    /// registration when it last started: see [`Grant`]. Declared anew
    /// at every start, so it changes as the image does. Absent when
    /// empty — an agent whose container declared none, or has never
    /// started.
    #[serde(default, skip_serializing_if = "Vec::is_empty")]
    pub permissions: Vec<Grant>,
    /// Its tags, sorted bytewise: what
    /// [`tag`](crate::civilization::endpoints::agents::tag) put on it and
    /// [`untag`](crate::civilization::endpoints::agents::untag) has not taken
    /// off. Absent when empty.
    #[serde(default, skip_serializing_if = "Vec::is_empty")]
    pub tags: Vec<String>,
    /// Where it is held on other civilizations: one [`External`] for each
    /// civilization and route it lists a tool of, or still owes a delete.
    /// Absent when empty.
    #[serde(default, skip_serializing_if = "Vec::is_empty")]
    pub external: Vec<External>,
}

/// An agent deleted here that is still held on another civilization: what is
/// left of it until each of its [`External`] records is done with.
#[derive(Debug, Clone, PartialEq, Serialize, Deserialize)]
#[derive(schemars::JsonSchema)]
pub struct Deleted {
    /// The template it was made from, by id.
    pub template: String,
    /// Its number among the agents made from that template.
    pub index: u64,
    /// Where it is still held, each owing a delete. Never empty: an
    /// item with none left is removed.
    pub external: Vec<External>,
}

/// This civilization's record of an agent held on another civilization, by this
/// civilization's account there, as one of that account's
/// [`accounts agents`](crate::civilization::endpoints::accounts::agents).
/// The civilization keeps it in step with the agent: held, with exactly the
/// tools of that civilization and route the agent lists, while it lists any,
/// and deleted once it lists none. The rules:
///
/// 1. **In step, or pending.** `pending` is whether the other civilization
///    is still to be brought in step: a sync that failed, which the
///    civilization tries again, waiting 5 seconds after the first failure and
///    twice as long after each that follows, to 5 minutes; and at
///    every start of the agent and of the civilization.
/// 2. **Renewed.** A record in step is renewed at the civilization's start
///    and every 24 hours after. One whose lease ends before it is
///    renewed is dropped here as it is there; the next sync makes it
///    again where the agent still lists a tool of that civilization.
#[derive(Debug, Clone, PartialEq, Eq, Serialize, Deserialize)]
#[derive(schemars::JsonSchema)]
pub struct External {
    /// The civilization record the agent is held through.
    pub civilization: CivilizationId,
    /// The route beyond it, as the agent's tool entries name it. Absent
    /// when empty.
    #[serde(default, skip_serializing_if = "Vec::is_empty")]
    pub route: Vec<CivilizationId>,
    /// When its lease there ends, as that civilization last answered.
    /// Absent before the first answer.
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub expires: Option<DateTime<Utc>>,
    /// Whether the other civilization is still to be brought in step: rule 1.
    pub pending: bool,
    /// Why the last attempt failed, in words, while `pending`. Absent
    /// otherwise.
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub error: Option<String>,
}

/// One item of an agents list or get: an agent, or what is left of one
/// deleted that is still held elsewhere. Tagged `kind`:
/// `{"kind":"agent",…}` or `{"kind":"deleted",…}`.
#[derive(Debug, Clone, PartialEq, Serialize, Deserialize)]
#[derive(schemars::JsonSchema)]
#[serde(tag = "kind", rename_all = "snake_case")]
pub enum Item {
    /// An agent: see [`Agent`].
    Agent(Agent),
    /// An agent deleted, still held elsewhere: see [`Deleted`].
    Deleted(Deleted),
}

impl Item {
    /// The agent, where the item is one that is not deleted.
    pub fn agent(&self) -> Option<&Agent> {
        match self {
            Item::Agent(agent) => Some(agent),
            Item::Deleted(_) => None,
        }
    }
}

/// Keyed by the template and the index, which together name the
/// agent once and for all; the name is not in it. A deleted agent's
/// index is never given again, so the two kinds never share a key.
impl Keyed for Item {
    type Key = (String, u64);

    fn key(&self) -> (String, u64) {
        match self {
            Item::Agent(agent) => (agent.template.clone(), agent.index),
            Item::Deleted(deleted) => (deleted.template.clone(), deleted.index),
        }
    }
}
