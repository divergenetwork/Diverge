//! Whether what a compartment would be of is there.

use diverge_sdk::daemon::endpoints::postgres::compartments::Kind;
use sqlx::PgConnection;

use crate::store::Error;

/// Whether the template a `template` compartment would be of is
/// there: an agent's or a tool's, on record and not deleted; a
/// dependency template's, its body.
pub async fn template_exists(conn: &mut PgConnection, kind: Kind, template: &str) -> Result<bool, Error> {
    let query = match kind {
        Kind::Agent => "SELECT 1 FROM diverge.agents_templates WHERE id = $1 AND NOT deleted",
        Kind::StandaloneTool => "SELECT 1 FROM diverge.tools_templates WHERE id = $1 AND NOT deleted",
        Kind::DependencyTool => "SELECT 1 FROM diverge.dependencies WHERE id = $1",
    };
    Ok(sqlx::query(query).bind(template).fetch_optional(&mut *conn).await?.is_some())
}

/// The kind of the image an `image` compartment would be of, by its
/// digest, or `None` where no template there is contains it. The
/// rules:
///
/// 1. An image an agent template that is not deleted contains is an
///    agent's.
/// 2. Else one a tool template that is not deleted contains is a
///    standalone tool's.
/// 3. Else one a dependency template's body contains is a dependency
///    tool's.
///
/// One tool's image is made into standalone tools and declared as a
/// dependency alike, and has the one compartment: the kind is only
/// which family is found first, as a connection's is which reached it
/// first.
pub async fn image_kind(conn: &mut PgConnection, digest: &str) -> Result<Option<Kind>, Error> {
    let found = [
        (Kind::Agent, "SELECT 1 FROM diverge.agents_templates WHERE NOT deleted AND template->'image'->>'digest' = $1 LIMIT 1"),
        (Kind::StandaloneTool, "SELECT 1 FROM diverge.tools_templates WHERE NOT deleted AND template->'image'->>'digest' = $1 LIMIT 1"),
        (Kind::DependencyTool, "SELECT 1 FROM diverge.dependencies WHERE template->'image'->>'digest' = $1 LIMIT 1"),
    ];
    for (kind, query) in found {
        if sqlx::query(query).bind(digest).fetch_optional(&mut *conn).await?.is_some() {
            return Ok(Some(kind));
        }
    }
    Ok(None)
}
