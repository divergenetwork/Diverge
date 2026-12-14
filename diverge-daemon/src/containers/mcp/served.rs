//! The tools one run is served.

use std::collections::HashMap;

use tokio::sync::watch;

use super::Registry;
use crate::containers::ToolKey;
use crate::store::DependencyToolId;
use crate::store::connected_standalone_tools::ConnectedTool;
use crate::store::tools::Tool;

/// One served tool: an attached record, standalone or connected, whose
/// run — up or not, and a new one after every end — is the live set's
/// to find; or a dependency tool, by its row, whose run is the live
/// set's to find as well: a lazy one of the agent's own, a lazy one
/// shared with other agents, or an eager one. Whichever it is, it is
/// deployed with the agent — at the agent's start, and again before a
/// message is delivered where it has gone down — and an exchange that
/// finds it down all the same starts it.
pub enum Entry {
    /// A standalone tool the agent has, directly or through its
    /// template: its record. Its run is looked up at every use and
    /// started at the first that finds none.
    Attached {
        /// The record.
        tool: Tool,
    },
    /// A connected tool the agent has, directly or through its
    /// template: its record. Its connect is looked up at every use and
    /// opened at the first that finds none.
    Connected {
        /// The record.
        tool: ConnectedTool,
    },
    /// A lazy dependency tool that is the agent's alone, its scope
    /// `instance`: deployed at the agent's registration, and its run
    /// looked up at every use and started at the first that finds
    /// none.
    Own {
        /// The row.
        id: DependencyToolId,
        /// The template it was made from, by id.
        template: String,
    },
    /// A lazy dependency tool the agent shares with others, its scope
    /// `template`: its run looked up at every use and
    /// started at the first that finds none.
    Shared {
        /// The row.
        id: DependencyToolId,
        /// The template it was made from, by id.
        template: String,
    },
    /// An eager tool the agent is attached to: kept by the daemon while
    /// any agent is, its run looked up when it is called.
    Eager {
        /// The row.
        id: DependencyToolId,
        /// The template it was made from, by id.
        template: String,
    },
}

/// The tools one run is served, in the order it was given them, each
/// under its prefix once it has one, the revision
/// every listener announces the merged lists by when the set changes,
/// and the word to the daemon's own relay of the tools' notifications
/// whenever the set or a served tool's run changed. The rules of a
/// tool's prefix:
///
/// 1. **A tool is served before it is named.** It is put in the set
///    with no prefix, since its name is its own server's and it may
///    not have run: nothing lists it and no call finds it until it is
///    named.
/// 2. **It is named when its run is found up** — [`name`](Self::name),
///    by its run's name — by whoever finds it: an exchange that looks
///    its run up, or the pass that follows the deploying of every tool
///    the agent is served. Every such finder goes over the set in its
///    order, so tools of one name take their numbers in that order.
/// 3. **Naming is the change the listeners hear.** The merged lists
///    gain what the tool lists at that moment, and not when it was put
///    in the set.
pub struct Served {
    registry: Registry<ToolKey>,
    entries: HashMap<ToolKey, Entry>,
    /// The keys of `entries`, in the order they were first put in.
    order: Vec<ToolKey>,
    /// Bumped at every change of the set: what every notification
    /// stream announces both merged lists by. A watch, so no listener can
    /// fall behind it, and any number of changes is one wake.
    revision: watch::Sender<u64>,
    /// Bumped at every change of the set and every start of a served
    /// tool's run: what the notifications relay keeps in step with.
    generation: watch::Sender<u64>,
}

impl Default for Served {
    fn default() -> Self {
        Served::new()
    }
}

impl Served {
    /// Nothing served.
    pub fn new() -> Self {
        Served {
            registry: Registry::new(),
            entries: HashMap::new(),
            order: Vec::new(),
            revision: watch::channel(0).0,
            generation: watch::channel(0).0,
        }
    }

    /// Serve the attached tool, idle and not yet named. One served
    /// already keeps its prefix, its place and its entry.
    pub fn insert(&mut self, tool: Tool) {
        let key = ToolKey::Record(tool.id);
        self.place(key);
        self.entries.entry(key).or_insert(Entry::Attached { tool });
    }

    /// Serve the attached connected tool, idle and not yet named. One
    /// served already keeps its prefix, its place and its entry.
    pub fn insert_connected(&mut self, tool: ConnectedTool) {
        let key = ToolKey::Connected(tool.id);
        self.place(key);
        self.entries.entry(key).or_insert(Entry::Connected { tool });
    }

    /// Serve the agent's own lazy dependency tool, not yet named. One
    /// served already keeps its prefix and its place.
    pub fn insert_own(&mut self, id: DependencyToolId, template: &str) {
        let key = ToolKey::Dependency(id);
        self.place(key);
        self.entries.insert(
            key,
            Entry::Own {
                id,
                template: template.to_string(),
            },
        );
    }

    /// Serve the shared lazy dependency tool, idle and not yet named.
    /// One served already keeps its prefix and its place.
    pub fn insert_shared(&mut self, id: DependencyToolId, template: &str) {
        let key = ToolKey::Dependency(id);
        self.place(key);
        self.entries.insert(
            key,
            Entry::Shared {
                id,
                template: template.to_string(),
            },
        );
    }

    /// Serve the eager tool, not yet named. One served already keeps
    /// its prefix and its place.
    pub fn insert_eager(&mut self, id: DependencyToolId, template: &str) {
        let key = ToolKey::Dependency(id);
        self.place(key);
        self.entries.insert(
            key,
            Entry::Eager {
                id,
                template: template.to_string(),
            },
        );
    }

    /// The key's place in the order: the last, where it has none.
    fn place(&mut self, key: ToolKey) {
        if !self.entries.contains_key(&key) {
            self.order.push(key);
        }
    }

    /// Rule 2: name the served tool by its run's `name`, folded
    /// already, where it has no prefix yet; the prefix it is served
    /// under, or `None` where it is not served. Rule 3: a tool named
    /// now is the set's change.
    pub fn name(&mut self, key: ToolKey, name: &str) -> Option<String> {
        if !self.entries.contains_key(&key) {
            return None;
        }
        if let Some(prefix) = self.registry.prefix(&key) {
            return Some(prefix.to_string());
        }
        let prefix = self.registry.assign(key, name);
        self.changed();
        Some(prefix)
    }

    /// Say the set changed, where nothing was named: a tool put in the
    /// set on a run that is live, whose agent lists its tools again on
    /// hearing so, which finds the tool's run and names it.
    pub fn announce(&self) {
        self.changed();
    }

    /// A served tool's run started: the relay of the tools'
    /// notifications is told to look again.
    pub fn started(&self) {
        self.bump();
    }

    /// The tool leaves: its prefix is free, and its place.
    pub fn remove(&mut self, key: ToolKey) -> Option<Entry> {
        let entry = self.entries.remove(&key);
        if entry.is_some() {
            self.order.retain(|placed| *placed != key);
            self.registry.release(&key);
            self.changed();
        }
        entry
    }

    /// The entry for the tool, if served.
    pub fn entry(&self, key: ToolKey) -> Option<&Entry> {
        self.entries.get(&key)
    }

    /// Every served tool, by key, in the order the run was given
    /// them, named or not.
    pub fn keys(&self) -> Vec<ToolKey> {
        self.order.clone()
    }

    /// Every lazy dependency tool that is the agent's alone, by id,
    /// in no order: those among them that mount the agent's files go
    /// down with the agent's container.
    pub fn own(&self) -> Vec<DependencyToolId> {
        self.entries
            .values()
            .filter_map(|entry| match entry {
                Entry::Own { id, .. } => Some(*id),
                Entry::Attached { .. } | Entry::Connected { .. } | Entry::Shared { .. } | Entry::Eager { .. } => None,
            })
            .collect()
    }

    /// Every eager tool, by id, in no order.
    pub fn eager(&self) -> Vec<DependencyToolId> {
        self.entries
            .values()
            .filter_map(|entry| match entry {
                Entry::Eager { id, .. } => Some(*id),
                Entry::Attached { .. } | Entry::Connected { .. } | Entry::Own { .. } | Entry::Shared { .. } => None,
            })
            .collect()
    }

    /// The tool's prefix, once it is named.
    pub fn prefix(&self, key: ToolKey) -> Option<String> {
        self.registry.prefix(&key).map(str::to_string)
    }

    /// The tool a prefix belongs to.
    pub fn owner(&self, prefix: &str) -> Option<ToolKey> {
        self.registry.owner(prefix).copied()
    }

    /// Every change of the set from now on: what a notification stream
    /// announces both merged lists by.
    pub fn revision(&self) -> watch::Receiver<u64> {
        self.revision.subscribe()
    }

    /// Every change of the set, and every start of a served tool's
    /// run, from now on: what the relay of the tools' notifications
    /// keeps in step with.
    pub fn generation(&self) -> watch::Receiver<u64> {
        self.generation.subscribe()
    }

    /// The set changed: the revision bumps, and every listener announces
    /// that the merged tool list and resource list changed; the relay is
    /// told too.
    fn changed(&self) {
        self.revision.send_modify(|revision| *revision = revision.wrapping_add(1));
        self.bump();
    }

    /// The relay is told to look again.
    fn bump(&self) {
        self.generation.send_modify(|generation| *generation = generation.wrapping_add(1));
    }
}
