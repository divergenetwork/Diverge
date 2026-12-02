//! Putting a dependency template's body on record.

use diverge_sdk::shared::containers::dependencies::Template;
use sqlx::PgConnection;
use sqlx::types::Json;

use crate::store::Error;

/// Insert the body under the id the caller hashed it to; one there
/// already is left as it is, since the same hash is the same body.
/// Either way its row is locked for the transaction, as
/// [`lock`](super::lock) locks it: a registration holds the body of
/// every template it declares until it commits, so that a removal of
/// the template's tools waits for its attachments.
pub async fn create(conn: &mut PgConnection, id: &str, template: &Template) -> Result<(), Error> {
    sqlx::query("INSERT INTO diverge.dependencies (id, template) VALUES ($1, $2) ON CONFLICT (id) DO UPDATE SET id = EXCLUDED.id")
        .bind(id)
        .bind(Json(template))
        .execute(&mut *conn)
        .await?;
    Ok(())
}
