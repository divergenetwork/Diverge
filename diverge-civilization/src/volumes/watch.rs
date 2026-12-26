//! Keeping a provider's mirror, while the provider is connected.

use std::sync::Arc;
use std::time::Instant;

use diverge_sdk::provider::endpoints::volumes::list::client::{execute, request};
use diverge_sdk::provider::endpoints::volumes::list::server::response::Frame;
use diverge_sdk::shared::Identity;
use futures_util::StreamExt as _;

use super::Mirror;
use crate::civilization::{Civilization, Kind};
use crate::pool::{PAUSE, Picked, Pool};
use crate::providers::Link;

/// Keep the volumes of `provider` listed for as long as this is run:
/// what the provider's services run while it is connected — see
/// [`serve`](crate::providers::serve). The rules:
///
/// 1. **One listing to a provider**, whatever the number of its
///    connections: opened on a connection picked from `pool`, and
///    kept until it ends.
/// 2. **A fresh mirror for each listing.** The mirror a listing
///    feeds is made as the listing is opened, and takes the place of
///    the one before: so what an ended listing left is read by
///    nobody, and whoever asks meanwhile waits for the new one to be
///    whole.
/// 3. **A listing that ends is opened again**, on a connection
///    picked then: the connection under it ended while the provider
///    has others, or the provider ended the listing. At once, where
///    the listing had lasted; else after what is left of the pause
///    every supervisor here takes, so a listing that will not open is
///    asked for once a pause.
/// 4. **No connection is a failed listing**: the mirror is marked
///    failed with why, as for a listing that could not open.
pub async fn keep(civilization: &Arc<Civilization>, provider: &Identity, pool: &Arc<Pool<Link>>) {
    loop {
        let began = Instant::now();
        // Rule 2.
        let mirror = civilization.live.mirror_provider(provider.clone()).await;
        civilization.live.changed(Kind::Volumes);
        match pool.pick().await {
            Ok(picked) => watch(civilization, provider, &mirror, picked).await,
            // Rule 4.
            Err(down) => {
                mirror.failed(down.to_string());
                civilization.live.changed(Kind::Volumes);
            }
        }
        // Rule 3.
        tokio::time::sleep(PAUSE.saturating_sub(began.elapsed())).await;
    }
}

/// Open the provider's `volumes::list` on the connection `picked` and
/// keep `mirror` from it until the listing ends: every frame applied,
/// and the word that volumes changed said after each that changed
/// something. A listing that could not open, or that ends in the
/// provider's error, marks the mirror failed; the stream ending — its
/// connection gone — ends this and marks the mirror failed as well,
/// so that whoever waits for the listing to be whole is answered and
/// nobody reads a listing nothing feeds any more. The connection is
/// let go once the listing is open on it: the listing's own scope is
/// what keeps it. One connection carries one listing at most — see
/// [the endpoints](diverge_sdk::provider::endpoints#one-open-at-a-time)
/// — and a provider has one listing, so the refusal is met only where
/// a listing just ended is opened again on its own connection before
/// the provider let it go: it marks the mirror failed as an error
/// does, and the next is asked for after the pause.
///
/// Once per listing, when the provider says it is whole, the tags the
/// civilization keeps on `provider`'s volumes are [swept](sweep) against
/// it.
async fn watch(civilization: &Arc<Civilization>, provider: &Identity, mirror: &Arc<Mirror>, picked: Picked) {
    let opened = execute::execute(&picked, &request::Frame).await;
    drop(picked);
    let (mut listing, _stop) = match opened {
        Ok(opened) => opened,
        Err(error) => {
            mirror.failed(error.to_string());
            civilization.live.changed(Kind::Volumes);
            return;
        }
    };
    while let Some(item) = listing.next().await {
        let changed = match item {
            Ok(frame) => {
                let listed = matches!(frame, Frame::Listed);
                let changed = mirror.apply(frame).await;
                // The first `listed` of the connection, and no later
                // one. Waited for, before the next frame is read: a
                // volume is tagged only once the mirror holds it, and
                // the mirror is fed here alone, so no volume listed
                // after these names can be tagged and then swept.
                if listed && changed {
                    let names: Vec<String> = mirror.volumes().await.into_iter().map(|volume| volume.name).collect();
                    sweep(civilization, provider, &names).await;
                }
                changed
            }
            Err(execute::ExecuteStreamError::Refused(error)) => {
                mirror.failed(crate::images::describe(&error));
                true
            }
            Err(error) => {
                mirror.failed(error.to_string());
                true
            }
        };
        if changed {
            civilization.live.changed(Kind::Volumes);
        }
    }
    // The stream ended: nothing feeds the mirror from here.
    if !matches!(mirror.whole(), crate::images::Whole::Failed(_)) {
        mirror.failed("the provider's listing ended".to_string());
        civilization.live.changed(Kind::Volumes);
    }
}

/// The tags of every volume of `provider`'s that its whole listing
/// does not name, removed: `names` is that listing. The civilization keeps
/// nothing of a volume but its tags, and forgets them when it deletes
/// the volume; tags are left behind where it did not — the volume
/// deleted and the civilization ended before the tags went, or the volume
/// removed on the provider by another hand while the civilization was not
/// connected. A tag left behind is not idle: a volume later made
/// under the same name would bear it, and every grant that reaches by
/// that tag would reach the new volume. The rules:
///
/// - It runs once per listing, on the listing said whole, and the
///   listing is read on only once it is done. A listing still
///   arriving or one that failed sweeps nothing: only a whole listing
///   says what is not there.
/// - A volume the provider stops listing while connected is not swept
///   then: a volume the civilization deletes has its tags forgotten by the
///   delete, and any other is swept at the next connection.
/// - A provider that holds out no volumes is not listed, and its tags
///   are left.
/// - What is not in the listing is taken as gone for good. A provider
///   that comes back without a volume it will have again — a store
///   not mounted — has that volume's tags removed, and they are put
///   on again by hand.
/// - A store that refuses is let go: the tags stay, for the next
///   connection's sweep.
async fn sweep(civilization: &Civilization, provider: &Identity, names: &[String]) {
    let Ok(mut conn) = civilization.store.acquire().await else {
        return;
    };
    if let Ok(removed) = crate::store::volumes::keep_only(&mut conn, provider, names).await {
        if removed > 0 {
            civilization.live.changed(Kind::Volumes);
        }
    }
}
