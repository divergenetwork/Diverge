//! A tool given its paths.

use diverge_sdk::civilization::expose::Expose;
use serde_json::{Value, json};
use sqlx::PgConnection;

use crate::store::tools::exposures::{self, Exposed};
use crate::store::{self, AgentId, ToolId, agents, hash};

/// Give `tool`, which `conn`'s transaction made of `template` under
/// `owner`, the paths of `entries`, its template's; else why it may not
/// stand beside the tools there are, in a sentence, the transaction then
/// the caller's to drop: rule 8 of
/// [`expose`](diverge_sdk::civilization::expose). The rules:
///
/// 1. **One at a time.** A lock of the transaction's is taken first,
///    and held until it ends: see [`lock`](exposures::lock). Of two tools
///    made at once at one path, the second waits for the first, and then
///    finds the path its.
/// 2. **Among every tool on record**, whether anything has it or not: a
///    path is its tool's from the tool's making until its delete.
/// 3. **The path** is the one the entry names; else the first
///    thirty-two characters of the hash of the door and of what names
///    the tool once and for all: its template and its owner — the
///    owning agent
///    by its template and its index, never its name, which changes.
pub async fn claim(conn: &mut PgConnection, tool: ToolId, template: &str, owner: Option<AgentId>, entries: &[Expose]) -> Result<Option<String>, store::Error> {
    if entries.is_empty() {
        return Ok(None);
    }
    // Rule 1.
    exposures::lock(conn).await?;
    let owner = match owner {
        None => json!("template"),
        Some(id) => match agents::by_id(conn, id, false).await? {
            Some(agent) => json!({ "agent": { "template": agent.template, "index": agent.index } }),
            None => return Ok(Some("the agent that is to own the tool is not there".to_string())),
        },
    };
    let named = json!({ "template": template, "owner": owner });
    for (place, entry) in (0..).zip(entries) {
        let path = path_of(entry, &named)?;
        // Rule 2.
        if !exposures::add(conn, &Exposed { tool, door: entry.door, path: path.clone() }, place).await? {
            return Ok(Some(format!("the path `{path}` is another tool's: a tool has its paths until it is deleted")));
        }
    }
    Ok(None)
}

/// The path of one entry, by rule 3 of [`claim`]: `named` what names the
/// tool once and for all.
fn path_of(entry: &Expose, named: &Value) -> Result<String, store::Error> {
    match &entry.path {
        Some(path) => Ok(path.clone()),
        None => {
            let whole = hash::template_id(&json!({ "door": entry.door, "tool": named })).map_err(store::Error::Json)?;
            Ok(whole.chars().take(32).collect())
        }
    }
}
