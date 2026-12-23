//! Whose log: an agent's or a tool's, and what its entries are.

use std::path::{Path, PathBuf};

use chrono::{DateTime, Utc};
use diverge_sdk::civilization::agent_log as agent_log;
use diverge_sdk::civilization::command_log;
use diverge_sdk::civilization::tool_log;
use diverge_sdk::shared;
use serde::Serialize;
use serde::de::DeserializeOwned;

use crate::commands::AdminKey;
use crate::containers::ToolKey;
use crate::store::{AccountId, AgentId};

/// One entry of a log, as the wire sends it: an item with its place
/// and its time.
///
/// An error is the one item an entry is counted again on: the same
/// error kept again, with nothing between, as
/// [Repeats](agent_log::Error#repeats) states. A book whose items hold
/// no error has none to count.
pub trait Entry: Serialize + DeserializeOwned + Clone + PartialEq + Send + Sync + 'static {
    /// What the entry holds.
    type Item: Send + Sync + 'static;

    /// The entry numbered `logs_index`, kept at `created`: an error
    /// kept once, so its `count` is `1` and its `latest` is `created`.
    fn wrap(logs_index: u64, created: DateTime<Utc>, item: Self::Item) -> Self;

    /// When it was kept.
    fn created(&self) -> DateTime<Utc>;

    /// Its number in the log.
    fn logs_index(&self) -> u64;

    /// The error `item` is, where it is one.
    fn error_of(item: &Self::Item) -> Option<&shared::error::Error>;

    /// The error the entry holds, where it holds one.
    fn error(&self) -> Option<&shared::error::Error>;

    /// The entry's error counted `more` times again, the last of them
    /// kept at `latest`. Nothing, for an entry that holds no error.
    fn count(&mut self, more: u64, latest: DateTime<Utc>);

    /// How many times the entry's error was kept, and when last; the
    /// entry holding none, `None`.
    fn counted(&self) -> Option<(u64, DateTime<Utc>)>;
}

/// An agent's log's error item, `error` whole: its `count` and
/// `latest` are the append's to set, as [`Entry::wrap`] does.
pub fn agent_error(error: shared::error::Error) -> agent_log::Item {
    agent_log::Item::Error(agent_log::Error { r#type: Default::default(), error, count: 1, latest: DateTime::UNIX_EPOCH })
}

/// A tool's log's error item, `error` whole: its `count` and `latest`
/// are the append's to set, as [`Entry::wrap`] does.
pub fn tool_error(error: shared::error::Error) -> tool_log::Item {
    tool_log::Item::Error(tool_log::Error { error, count: 1, latest: DateTime::UNIX_EPOCH })
}

/// Whether `item` is counted on `latest`, the log's latest entry,
/// rather than kept as an entry of its own: both errors, and the same
/// error, member for member — rule 1 of
/// [Repeats](agent_log::Error#repeats).
pub fn repeats<E: Entry>(latest: &E, item: &E::Item) -> bool {
    matches!((latest.error(), E::error_of(item)), (Some(kept), Some(new)) if kept == new)
}

impl Entry for agent_log::ItemWrapper {
    type Item = agent_log::Item;

    fn wrap(logs_index: u64, created: DateTime<Utc>, mut item: Self::Item) -> Self {
        if let agent_log::Item::Error(error) = &mut item {
            error.count = 1;
            error.latest = created;
        }
        agent_log::ItemWrapper { logs_index, created, item }
    }

    fn created(&self) -> DateTime<Utc> {
        self.created
    }

    fn logs_index(&self) -> u64 {
        self.logs_index
    }

    fn error_of(item: &Self::Item) -> Option<&shared::error::Error> {
        match item {
            agent_log::Item::Error(error) => Some(&error.error),
            _ => None,
        }
    }

    fn error(&self) -> Option<&shared::error::Error> {
        Self::error_of(&self.item)
    }

    fn count(&mut self, more: u64, latest: DateTime<Utc>) {
        if let agent_log::Item::Error(error) = &mut self.item {
            error.count = error.count.saturating_add(more);
            error.latest = latest;
        }
    }

    fn counted(&self) -> Option<(u64, DateTime<Utc>)> {
        match &self.item {
            agent_log::Item::Error(error) => Some((error.count, error.latest)),
            _ => None,
        }
    }
}

/// A command log holds no error.
impl Entry for command_log::ItemWrapper {
    type Item = command_log::Item;

    fn wrap(logs_index: u64, created: DateTime<Utc>, item: Self::Item) -> Self {
        command_log::ItemWrapper { logs_index, created, item }
    }

    fn created(&self) -> DateTime<Utc> {
        self.created
    }

    fn logs_index(&self) -> u64 {
        self.logs_index
    }

    fn error_of(_item: &Self::Item) -> Option<&shared::error::Error> {
        None
    }

    fn error(&self) -> Option<&shared::error::Error> {
        None
    }

    fn count(&mut self, _more: u64, _latest: DateTime<Utc>) {}

    fn counted(&self) -> Option<(u64, DateTime<Utc>)> {
        None
    }
}

impl Entry for tool_log::ItemWrapper {
    type Item = tool_log::Item;

    fn wrap(logs_index: u64, created: DateTime<Utc>, mut item: Self::Item) -> Self {
        if let tool_log::Item::Error(error) = &mut item {
            error.count = 1;
            error.latest = created;
        }
        tool_log::ItemWrapper { logs_index, created, item }
    }

    fn created(&self) -> DateTime<Utc> {
        self.created
    }

    fn logs_index(&self) -> u64 {
        self.logs_index
    }

    fn error_of(item: &Self::Item) -> Option<&shared::error::Error> {
        match item {
            tool_log::Item::Error(error) => Some(&error.error),
            _ => None,
        }
    }

    fn error(&self) -> Option<&shared::error::Error> {
        Self::error_of(&self.item)
    }

    fn count(&mut self, more: u64, latest: DateTime<Utc>) {
        if let tool_log::Item::Error(error) = &mut self.item {
            error.count = error.count.saturating_add(more);
            error.latest = latest;
        }
    }

    fn counted(&self) -> Option<(u64, DateTime<Utc>)> {
        match &self.item {
            tool_log::Item::Error(error) => Some((error.count, error.latest)),
            _ => None,
        }
    }
}

/// Whose log: where it lies under the civilization's `<dir>`, and what its
/// entries are.
pub trait Book: Copy + Send + 'static {
    /// What one entry is.
    type Entry: Entry;

    /// The log's directory under `root`, the civilization's `<dir>`.
    fn dir(self, root: &Path) -> PathBuf;
}

/// An agent's log: `<dir>/agents/<id>/`.
impl Book for AgentId {
    type Entry = agent_log::ItemWrapper;

    fn dir(self, root: &Path) -> PathBuf {
        root.join("agents").join(self.0.to_string())
    }
}

/// A tool's log: `<dir>/tool_logs/<id>/`, this civilization's tool or
/// another civilization's alike. The rules of the name:
///
/// 1. **It is no folder a 1.0.3 civilization made.** That civilization kept tool
///    logs in three books — `tools`, `dependency_tools` and
///    `connected_standalone_tools` — by the ids of three tables this
///    civilization has none of. A tool here is a row of one table, numbered
///    from one again, so a log kept under an old book's name would be
///    read as the log of whichever new tool came to have its number.
/// 2. **The three old books are left as they are**: read by nothing,
///    and removed by nothing.
impl Book for ToolKey {
    type Entry = tool_log::ItemWrapper;

    fn dir(self, root: &Path) -> PathBuf {
        root.join("tool_logs").join(self.0.to_string())
    }
}

/// An account's command log: `<dir>/accounts/<id>/`.
impl Book for AccountId {
    type Entry = command_log::ItemWrapper;

    fn dir(self, root: &Path) -> PathBuf {
        root.join("accounts").join(self.0.to_string())
    }
}

/// An administrator's command log: `<dir>/admins/<key in hex>/`.
impl Book for AdminKey {
    type Entry = command_log::ItemWrapper;

    fn dir(self, root: &Path) -> PathBuf {
        root.join("admins").join(hex::encode(self.0))
    }
}
