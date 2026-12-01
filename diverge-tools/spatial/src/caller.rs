//! Who is calling, as the daemon attested it.
//!
//! The daemon sets one key on the `_meta` of every request a tool
//! receives — [`diverge.network`](diverge_sdk::shared::mcp::KEY) — and
//! replaces whatever arrived under it. Nothing here reads a caller the
//! request names in its arguments: an agent's place is its own, and a
//! caller that could name another could move it.

use diverge_sdk::shared::mcp::attestation::Caller;
use rmcp::model::MetaObject;

/// One agent of this daemon's, as the caller of a tool request: the
/// same three members the daemon's own key carries.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct AgentRef {
    /// The template it was made from.
    pub template: String,
    /// Its index among the agents made from that template.
    pub index: u64,
    /// Its name, when its create gave one.
    pub name: Option<String>,
}

impl AgentRef {
    /// The agent's key in the tool's database: its template and its
    /// index, which name it once and for all.
    pub fn key(&self) -> String {
        format!("{}#{}", self.template, self.index)
    }

    /// The agent's name for a plate: its own, or its key where it has
    /// none.
    pub fn label(&self) -> String {
        self.name.clone().unwrap_or_else(|| self.key())
    }
}

/// The caller the daemon attested on a request's `_meta`, if it
/// attested one this tool can read.
pub fn read(meta: &MetaObject) -> Option<Caller> {
    let value = meta.get(diverge_sdk::shared::mcp::KEY)?;
    serde_json::from_value(value.clone()).ok()
}

/// The agent calling, or why the world has nowhere to put the caller.
pub fn agent(meta: &MetaObject) -> Result<AgentRef, crate::failure::Failure> {
    match read(meta) {
        Some(Caller::Agent(agent)) => Ok(AgentRef { template: agent.key.template, index: agent.key.index, name: agent.key.name }),
        Some(Caller::Client { .. } | Caller::Tool { .. } | Caller::Public { .. }) | None => Err(crate::failure::Failure::NoCaller),
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn an_agent_key_is_its_template_and_index() {
        let agent = AgentRef { template: "t".into(), index: 7, name: Some("lookout".into()) };
        assert_eq!(agent.key(), "t#7");
        assert_eq!(agent.label(), "lookout");
        let unnamed = AgentRef { template: "t".into(), index: 7, name: None };
        assert_eq!(unnamed.label(), "t#7");
    }

    #[test]
    fn nothing_under_the_key_is_no_caller() {
        let meta = MetaObject::default();
        assert!(agent(&meta).is_err());
    }
}
