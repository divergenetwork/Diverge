//! Whether an authorizer comes to one of an agent's own tools.

use diverge_sdk::civilization::authorizer::Authorizer;
use diverge_sdk::civilization::key::exact;
use sqlx::PgConnection;

use crate::store::{self, tools_templates};

/// Whether `authorizer` is a tool `agent` owns, or a tool whose own
/// template's authorizer is, and so on up. An agent's program may not
/// declare a tool under such an authorizer: the agent could not be
/// deleted while the tool's template names it, nor the template while
/// the agent has the tool.
///
/// It ends: a template's id is the hash of what it names, so no template
/// comes to itself.
pub async fn owned(conn: &mut PgConnection, authorizer: &Authorizer, agent: &exact::Agent) -> Result<bool, store::Error> {
    let mut authorizer = authorizer.clone();
    loop {
        let template = match authorizer {
            Authorizer::Admin(_) => return Ok(false),
            Authorizer::Instance(named) if named.agent == *agent => return Ok(true),
            Authorizer::Instance(named) => named.template,
            Authorizer::Template(named) => named.template,
        };
        let Some(record) = tools_templates::by_id(conn, &template, false).await? else {
            return Ok(false);
        };
        authorizer = record.template.authorizer;
    }
}
