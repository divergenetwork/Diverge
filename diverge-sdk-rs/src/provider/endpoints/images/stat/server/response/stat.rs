//! What a stat says about an image.

use serde::{Deserialize, Serialize};

use crate::provider::endpoints::images::list::server::response::Image;

/// What a listing says about one image.
///
/// The listing's [`Image`] sits inside this as a field rather than
/// having its fields copied in, so there is one definition of what a
/// listing says. Postcard writes a nested struct as its fields in
/// place, so the wire reads `digest`, `bytes`, `created`,
/// `manifest_platforms`, `platforms`, `references`.
#[derive(Debug, Clone, PartialEq, Eq, Hash, Serialize, Deserialize)]
pub struct Stat {
    /// The image as a listing reports it: its digest, its size, when
    /// the caller came to own it, the platforms its manifest names,
    /// those of them the caller holds, and where the caller has
    /// published it.
    pub image: Image,
}
