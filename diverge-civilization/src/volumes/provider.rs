//! A provider's listing, as the civilization mirrors it.

use diverge_sdk::civilization::agent_log::Identity;
use diverge_sdk::civilization::reference;
use diverge_sdk::provider::endpoints::volumes::list::server::response::Volume;

use super::Fail;
use crate::civilization::Civilization;
use crate::images;
use crate::pool::Picked;

/// A connection to the provider: see [`images::handle`].
pub async fn handle(civilization: &Civilization, identity: &Identity) -> Result<Picked, Fail> {
    images::handle(civilization, identity).await.map_err(|error| Fail::Error(error.0))
}

/// Every volume the provider lists for the civilization, by name: the
/// civilization's mirror of the provider's listing, once the provider has
/// said it is whole. A provider not connected now is the error; one
/// whose listing failed is its error.
pub async fn list(civilization: &Civilization, identity: &Identity) -> Result<Vec<Volume>, Fail> {
    let Some(mirror) = civilization.live.mirror(identity).await else {
        return Err(Fail::Error("the provider is not connected now".to_string()));
    };
    mirror.listed().await?;
    Ok(mirror.volumes().await)
}

/// The volume as its provider lists it, if it does.
pub async fn find(civilization: &Civilization, volume: &reference::Volume) -> Result<Option<Volume>, Fail> {
    Ok(list(civilization, &volume.provider)
        .await?
        .into_iter()
        .find(|listed| listed.name == volume.name))
}
