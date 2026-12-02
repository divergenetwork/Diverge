//! Removing dependency tools.

use diverge_sdk::daemon::endpoints::postgres::compartments::Kind;
use diverge_sdk::shared::containers::info::Scope;
use sqlx::PgConnection;

use super::{DependencyTool, attachments, of_owner_agent, of_template};
use crate::database;
use crate::store::{AgentId, Error, dependencies, postgres_compartments};

/// Delete every tool of the template, under every owner; their
/// attachments go with them. The rows removed, for their states to be
/// retired; their compartments, and that no run is up, are the
/// caller's.
pub async fn delete_of_template(conn: &mut PgConnection, template: &str) -> Result<Vec<DependencyTool>, Error> {
    let removed = of_template(conn, template, true).await?;
    sqlx::query("DELETE FROM diverge.dependency_tools WHERE template = $1")
        .bind(template)
        .execute(&mut *conn)
        .await?;
    Ok(removed)
}

/// Delete every tool the agent owns: what the agent's delete does.
/// The rows removed, likewise.
pub async fn delete_of_owner_agent(conn: &mut PgConnection, agent: AgentId) -> Result<Vec<DependencyTool>, Error> {
    let removed = of_owner_agent(conn, agent).await?;
    sqlx::query("DELETE FROM diverge.dependency_tools WHERE owner_agent = $1")
        .bind(agent.0)
        .execute(&mut *conn)
        .await?;
    Ok(removed)
}

/// Remove, of each of the templates, what nothing keeps: called after
/// an agent is detached from tools of them, or deleted. The rules,
/// for one template:
///
/// 1. **Its body is locked first**, for the transaction: a
///    registration declaring the template, and a connection making
///    its compartment, hold the same lock, so each is seen whole here
///    or not begun.
/// 2. **A template whose `template` compartment is on record keeps
///    everything.** The compartment was made by a connection, and may
///    hold what a tool wrote; its tools and its body go by the
///    compartment's own delete alone.
/// 3. **A tool whose scope is `template` is kept by an agent attached
///    to it.** With none attached, and no compartment by rule 2, it is
///    removed: nothing declares it and it has kept nothing.
/// 4. **A tool whose scope is `instance` is its agent's**, and is
///    never removed here: it goes with its agent.
/// 5. **The body is removed with the template's last tool**, so that
///    a registration declaring the template anew makes it anew.
///
/// The image's `image` compartment keeps nothing here: it is every
/// template's of the image, and goes by its own delete. The rows
/// removed, for their states to be retired; that no run is left up is
/// the caller's.
pub async fn delete_unkept(conn: &mut PgConnection, templates: &[String]) -> Result<Vec<DependencyTool>, Error> {
    // In one order whoever calls, so that two removals never wait on
    // each other.
    let mut templates: Vec<&String> = templates.iter().collect();
    templates.sort();
    templates.dedup();
    let mut removed = Vec::new();
    for template in templates {
        // Rule 1.
        if !dependencies::lock(conn, template).await? {
            continue;
        }
        // Rule 2.
        let role = database::role_of(&database::template_of(Kind::DependencyTool, template));
        if postgres_compartments::by_role(conn, &role, false).await?.is_some() {
            continue;
        }
        let mut left = false;
        for tool in of_template(conn, template, true).await? {
            // Rules 3 and 4.
            if tool.scope != Scope::Template || !attachments::attached(conn, tool.id).await?.is_empty() {
                left = true;
                continue;
            }
            sqlx::query("DELETE FROM diverge.dependency_tools WHERE id = $1")
                .bind(tool.id.0)
                .execute(&mut *conn)
                .await?;
            removed.push(tool);
        }
        // Rule 5.
        if !left {
            dependencies::delete(conn, template).await?;
        }
    }
    Ok(removed)
}
