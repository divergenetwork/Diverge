//! Reading an image's answer off the record.

use diverge_sdk::shared::containers::info::Document;
use sqlx::{PgConnection, Row as _};
use sqlx::types::Json;

use crate::store::Error;

/// The document on record for the digest, or `None` when none is. One
/// that does not read as a document is an error.
pub async fn by_digest(conn: &mut PgConnection, digest: &str) -> Result<Option<Document>, Error> {
    let row = sqlx::query("SELECT document FROM diverge.image_info WHERE digest = $1")
        .bind(digest)
        .fetch_optional(&mut *conn)
        .await?;
    match row {
        Some(row) => {
            let Json(document) = row.try_get::<Json<Document>, _>("document")?;
            Ok(Some(document))
        }
        None => Ok(None),
    }
}
