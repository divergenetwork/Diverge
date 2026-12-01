//! What the records want exposed, now.

use diverge_sdk::daemon::agent_log::Identity;
use diverge_sdk::daemon::expose::{Door, Expose};
use serde_json::{Value, json};

use crate::containers::ToolKey;
use crate::containers::effective::Effective;
use crate::daemon::Daemon;
use crate::store::{self, agents, dependency_tools, hash, tools, tools_templates};

/// One exposure the records want: whose it is, through which door, at
/// which path, and on which provider — or why no provider will do.
#[derive(Debug, Clone)]
pub(super) struct Wanted {
    /// The tool.
    pub tool: ToolKey,
    /// The door.
    pub door: Door,
    /// The provider, by rule 2; or the reason there is none.
    pub provider: Result<Identity, String>,
    /// The path, by rule 3.
    pub path: String,
}

/// Every exposure the records want, each tool's in the order of its
/// entries. The rules, which are those of
/// [`expose`](diverge_sdk::daemon::expose):
///
/// 1. **Whose.** A standalone tool's are its template's entries, in
///    order, and then its own. A dependency tool's are its
///    template's, and only while an agent is attached to it: while
///    some agent's latest registration declares it. A standalone tool
///    whose template is not live wants none.
/// 2. **The provider.** The one the entry names, where it is
///    connected and offers `expose`; an entry naming one that is not,
///    or does not, has none, and no other is taken in its place. An
///    entry naming none: the tool's own provider — its template's, or
///    its own — where it is connected and offers `expose`; else the
///    first provider on the daemon's record, in the record's order,
///    that is and does. None that is and does: none.
/// 3. **The path.** The one the entry names; else the first
///    thirty-two characters of the hash of the door and of what names
///    the tool once and for all: its template and its index, or, of a
///    dependency tool, its template and its owner — the owning agent
///    by its template and its index, never its name, which changes.
pub(super) async fn wanted(daemon: &Daemon) -> Result<Vec<Wanted>, store::Error> {
    // Rule 2: who exposes, now.
    let mut exposing = Vec::new();
    for identity in daemon.providers.identities() {
        if daemon.live.capabilities(&identity).await.is_some_and(|info| info.capabilities.expose.is_some()) {
            exposing.push(identity);
        }
    }
    let mut conn = daemon.store.acquire().await?;
    let mut all = Vec::new();
    // Rule 1: the standalone tools.
    let templates = tools_templates::all(&mut conn).await?;
    for tool in tools::all(&mut conn).await? {
        let Some(template) = templates.iter().find(|template| template.id == tool.template) else {
            continue;
        };
        let own = Effective::of_tool(&template.template, &tool).provider;
        let named = json!({ "template": tool.template, "index": tool.index });
        for entry in template.template.r#type.expose.iter().chain(&tool.expose) {
            all.push(want(ToolKey::Record(tool.id), entry, own.as_ref(), &exposing, &named)?);
        }
    }
    // Rule 1: the dependency tools some agent declares.
    let attachments = dependency_tools::attachments::all(&mut conn).await?;
    let records = agents::all(&mut conn).await?;
    for tool in dependency_tools::all(&mut conn).await? {
        if tool.declared.expose.is_empty() || !attachments.iter().any(|attachment| attachment.tool == tool.id) {
            continue;
        }
        let owner = match tool.owner_agent {
            None => json!("template"),
            Some(id) => match records.iter().find(|agent| agent.id == id) {
                Some(agent) => json!({ "agent": { "template": agent.template, "index": agent.index } }),
                // Its agent is gone, and it with it.
                None => continue,
            },
        };
        let own = tool.declared.provider.as_ref().map(|provider| provider.identity.clone());
        let named = json!({ "template": tool.template, "owner": owner });
        for entry in &tool.declared.expose {
            all.push(want(ToolKey::Dependency(tool.id), entry, own.as_ref(), &exposing, &named)?);
        }
    }
    Ok(all)
}

/// One entry of `tool`'s, with its provider by rule 2 and its path by
/// rule 3: `own` the tool's own provider, `exposing` every provider
/// that is connected and offers `expose`, in the record's order, and
/// `named` what names the tool once and for all.
fn want(tool: ToolKey, entry: &Expose, own: Option<&Identity>, exposing: &[Identity], named: &Value) -> Result<Wanted, store::Error> {
    // Rule 2.
    let provider = match &entry.provider {
        Some(named) if exposing.contains(named) => Ok(named.clone()),
        Some(named) => Err(format!("the provider {named} is not connected, or does not expose")),
        None => own
            .filter(|own| exposing.contains(own))
            .or(exposing.first())
            .cloned()
            .ok_or_else(|| "no connected provider exposes".to_string()),
    };
    // Rule 3.
    let path = match &entry.path {
        Some(path) => path.clone(),
        None => {
            let whole = hash::template_id(&json!({ "door": entry.door, "tool": named })).map_err(store::Error::Json)?;
            whole.chars().take(32).collect()
        }
    };
    Ok(Wanted {
        tool,
        door: entry.door,
        provider,
        path,
    })
}
