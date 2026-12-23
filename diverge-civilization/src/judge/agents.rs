//! Judging requests over agents.
//!
//! The shape of [`accounts`](super::accounts): a making action — the
//! create — is held or it is not; an action over an agent is allowed
//! by a grant that holds it and whose `within` reaches the agent —
//! `any`, or the agents list filter as [`filter::agents::test`] reads
//! it, with whether a loop runs in the agent now, which the caller
//! knows — or, a tool's, by an action held within `attached` where
//! the agent is attached to the tool, whatever its activity (an
//! agent's own `attached` reaches no agent), or by an
//! action held over a list of agents that lists this one by its
//! template and index; a
//! tagging action by a grant that holds it, reaches the agent, and
//! covers every tag named.

use diverge_sdk::civilization::endpoints::agents::list::client::request::Filter;
use diverge_sdk::civilization::grant::agents::{Make, Over, Permission};
use diverge_sdk::civilization::grant::{Tagging, Within};

use super::{AgentState, Standing};
use super::filter;
use crate::store::agents::Agent;

/// Whether the standing may create an agent.
pub fn create(standing: &Standing) -> bool {
    if standing.admin() {
        return true;
    }
    standing
        .agents()
        .any(|permission| matches!(permission, Permission::Make(makes) if makes.contains(&Make::Create)))
}

/// Whether the standing holds `action` over any agent at all: by a
/// grant, or within `attached` where any agent is attached.
pub fn holds(standing: &Standing, action: Over) -> bool {
    if standing.admin() {
        return true;
    }
    standing.attached_agents_hold(action)
        || standing.own_agents_hold(action)
        || standing
            .agents()
            .any(|permission| matches!(permission, Permission::Over { actions, .. } if actions.contains(&action)))
}

/// Whether the standing may do `action` to `agent`, given whether a
/// loop runs in it now: by a grant that reaches it — every agent, the
/// agents it lists, or by tags — or within `attached` where the agent
/// is attached to the standing's tool.
pub fn over(standing: &Standing, action: Over, agent: &Agent, state: AgentState) -> bool {
    if standing.admin() {
        return true;
    }
    standing.attached_agent(action, agent.id)
        || standing.own_agent(action, agent.id)
        || standing.agents().any(|permission| match permission {
            Permission::Over { actions, within } => actions.contains(&action) && reaches(within, agent, state),
            _ => false,
        })
}

/// Whether the standing holds the tagging `action` over any agent at
/// all.
pub fn holds_tagging(standing: &Standing, action: Tagging) -> bool {
    if standing.admin() {
        return true;
    }
    standing.attached_agents_tagging_hold(action)
        || standing.own_agents_tagging_hold(action)
        || standing
            .agents()
            .any(|permission| matches!(permission, Permission::Tags { actions, .. } if actions.contains(&action)))
}

/// Whether the standing may put `tags` on `agent`, or take them off,
/// as `action` says.
pub fn tagging(standing: &Standing, action: Tagging, agent: &Agent, state: AgentState, tags: &[String]) -> bool {
    if standing.admin() {
        return true;
    }
    standing.attached_agent_tagging(action, agent.id, tags)
        || standing.own_agent_tagging(action, agent.id, tags)
        || standing.agents().any(|permission| match permission {
            Permission::Tags {
                actions,
                within,
                tags: scope,
            } => actions.contains(&action) && reaches(within, agent, state) && covers(scope, tags),
            _ => false,
        })
}

/// Whether a grant's `within` reaches the agent.
pub(super) fn reaches(within: &Within<Filter>, agent: &Agent, state: AgentState) -> bool {
    match within {
        Within::Any => true,
        Within::Only(filter) => filter::agents::test(filter, agent, state),
    }
}

/// Whether a grant's tag scope names every one of `tags`.
fn covers(scope: &Within<Vec<String>>, tags: &[String]) -> bool {
    match scope {
        Within::Any => true,
        Within::Only(allowed) => tags.iter().all(|tag| allowed.contains(tag)),
    }
}

/// Whether the standing may do `action` over an agent deleted that is
/// still held on another civilization — of `template`, numbered `index` —
/// which has no record of its own left to be judged by. The rules:
///
/// 1. **An administrator may.**
/// 2. **A grant reaches it** where its `within` is `"any"`, or a
///    filter that names nothing of an agent but [`deleted`] passes:
///    its template and its index, and nothing a deleted agent no
///    longer has.
pub fn over_deleted(standing: &Standing, action: Over, template: &str, index: u64) -> bool {
    if standing.admin() {
        return true;
    }
    standing.agents().any(|permission| match permission {
        Permission::Over { actions, within } => actions.contains(&action) && match within {
            Within::Any => true,
            Within::Only(filter) => deleted(filter, template, index),
        },
        _ => false,
    })
}

/// Whether a deleted agent — of `template`, numbered `index` — passes
/// `filter`: its `agents` and `templates` name it, where given, and no
/// member it cannot pass is given — a name, a creator, whether it
/// runs, a tool, a tag, when it was made.
pub fn deleted(filter: &Filter, template: &str, index: u64) -> bool {
    let named = filter.agents.is_empty() || filter.agents.iter().any(|key| key.template == template && key.index == index);
    let of = filter.templates.is_empty() || filter.templates.iter().any(|one| one == template);
    let narrowed = !filter.names.is_empty()
        || !filter.creators.is_empty()
        || filter.active.is_some()
        || filter.deployed.is_some()
        || !filter.tool_templates.is_empty()
        || !filter.all_tags.is_empty()
        || !filter.any_tags.is_empty()
        || filter.created_from.is_some()
        || filter.created_to.is_some();
    named && of && !narrowed
}
