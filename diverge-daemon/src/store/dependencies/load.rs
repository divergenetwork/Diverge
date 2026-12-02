//! Loading a dependency template's body.

use diverge_sdk::shared::containers::dependencies::Template;
use sqlx::{PgConnection, Row as _};
use sqlx::types::Json;

use crate::store::Error;

/// Lock the body under the id for the transaction, and whether it is
/// there. The body is what everything that makes or removes a tool of
/// the template, or the template's compartment, is serialized on.
pub async fn lock(conn: &mut PgConnection, id: &str) -> Result<bool, Error> {
    let row = sqlx::query("SELECT 1 FROM diverge.dependencies WHERE id = $1 FOR UPDATE")
        .bind(id)
        .fetch_optional(&mut *conn)
        .await?;
    Ok(row.is_some())
}

/// The body under the id, if any.
pub async fn by_id(conn: &mut PgConnection, id: &str) -> Result<Option<Template>, Error> {
    let row = sqlx::query("SELECT template FROM diverge.dependencies WHERE id = $1")
        .bind(id)
        .fetch_optional(&mut *conn)
        .await?;
    match row {
        Some(row) => {
            let Json(template): Json<Template> = row.try_get("template")?;
            Ok(Some(template))
        }
        None => Ok(None),
    }
}
