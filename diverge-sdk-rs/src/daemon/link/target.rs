//! What a link is to.

use crate::daemon::endpoints::daemons::DaemonId;
use crate::shared::Identity;

use super::Tab;

/// An agent, once and for all: its template and its index.
#[derive(Debug, Clone, PartialEq, Eq, Hash)]
pub struct Agent {
    /// The template the agent was made from, by id.
    pub template: String,
    /// Its number among the agents ever made from that template.
    pub index: u64,
}

/// The thing a link is to, named once and for all: rule 3 of
/// [`link`](super).
#[derive(Debug, Clone, PartialEq, Eq, Hash)]
pub enum Target {
    /// An account, by its identity.
    Account(Identity),
    /// An agent.
    Agent(Agent),
    /// A standalone tool, by its template and its index.
    StandaloneTool {
        /// The tool template, by id.
        template: String,
        /// Its number among the tools ever made from that template.
        index: u64,
    },
    /// A connected tool: another daemon's standalone tool, held on
    /// the daemon the link is read against.
    ConnectedStandaloneTool {
        /// The daemon the tool is on, by the ID of the record the
        /// daemon the link is read against keeps of it.
        daemon: DaemonId,
        /// The tool's template on that daemon, by id.
        template: String,
        /// The tool's index on that daemon.
        tool_index: u64,
        /// Its number among the connected tools ever held from that
        /// tool.
        index: u64,
    },
    /// A dependency tool, by its template and whose it is.
    DependencyTool {
        /// The dependency template, by id.
        template: String,
        /// The one agent it is for, where its scope is `instance`;
        /// `None` where its scope is `template`.
        agent: Option<Agent>,
    },
}

impl Target {
    /// The family's word, as a link writes it.
    pub fn family(&self) -> &'static str {
        match self {
            Target::Account(_) => "accounts",
            Target::Agent(_) => "agents",
            Target::StandaloneTool { .. } => "standalone-tools",
            Target::ConnectedStandaloneTool { .. } => "connected-standalone-tools",
            Target::DependencyTool { .. } => "dependency-tools",
        }
    }

    /// Whether a thing of this kind has the tab: rule 4. Whether this
    /// one does — a tool whose image declares no frontend has none —
    /// is found when the link is pressed.
    pub fn has(&self, tab: Tab) -> bool {
        match self {
            Target::Account(_) | Target::ConnectedStandaloneTool { .. } => tab == Tab::Logs,
            Target::Agent(_) => tab != Tab::Frontend,
            Target::StandaloneTool { .. } | Target::DependencyTool { .. } => true,
        }
    }
}
