//! What is exposed, as a get and a list answer it.

use diverge_sdk::civilization::expose::Exposure;

use crate::civilization::Civilization;
use crate::store::tools::exposures::Exposed;

/// A tool's paths, each with its URL: rule 2 of
/// [`expose`](diverge_sdk::civilization::expose).
pub fn shown(civilization: &Civilization, paths: &[Exposed]) -> Vec<Exposure> {
    paths
        .iter()
        .map(|exposed| Exposure {
            door: exposed.door,
            path: exposed.path.clone(),
            url: format!("{}/{}", civilization.url, exposed.path),
        })
        .collect()
}
