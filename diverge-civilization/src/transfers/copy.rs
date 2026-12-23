//! The copy itself.

use std::sync::Arc;

use diverge_sdk::civilization::reference;
use diverge_sdk::civilization::transfer::Destination;
use diverge_sdk::wire::server::scope_handle::ScopeHandle;

use super::{Fail, Sink, Source};
use crate::containers::files;
use crate::civilization::{Civilization, VolumeHold};
use crate::volumes::{self, Found};

/// Copy what is at `path` in `source` to `destination`: the
/// destination resolved, every volume at either end taken, the
/// files found and landed one by one, everything let go after.
///
/// `scope` is the request's, and its end is the copy's. The rules:
///
/// 1. The client's cancel, or its connection gone, ends the copy where
///    it is: the read and the write under way are let go, which
///    cancels each where it runs — the source is read no further, and
///    the file being written is as it was.
/// 2. Files that landed before it stay.
/// 3. Every volume taken is let go after, as for a copy that ended any
///    other way. The answer is [`Fail::Cancelled`], which nobody is
///    left to read.
pub async fn copy(civilization: &Arc<Civilization>, scope: &ScopeHandle, source: Source, path: &[String], destination: Destination) -> Result<(), Fail> {
    let sink = Sink::resolve(civilization, destination).await?;
    let mut taken: Vec<reference::Volume> = Vec::new();
    let mut holds: Vec<VolumeHold> = Vec::new();
    for volume in source.volume().into_iter().chain(sink.volume()) {
        if taken.contains(volume) {
            continue;
        }
        let Some(hold) = civilization.live.take_volume(volume).await else {
            for hold in holds {
                hold.release().await;
            }
            return Err(Fail::Held);
        };
        taken.push(volume.clone());
        holds.push(hold);
    }
    let outcome = tokio::select! {
        outcome = land(civilization, &source, path, &sink) => outcome,
        // Rule 1.
        _ = scope.over() => Err(Fail::Cancelled),
    };
    for hold in holds {
        hold.release().await;
    }
    outcome
}

/// The files found at the source and landed in the sink.
async fn land(civilization: &Arc<Civilization>, source: &Source, path: &[String], sink: &Sink) -> Result<(), Fail> {
    let files: Vec<Vec<String>> = match source.entry_at(civilization, path).await? {
        Found::File(_) => vec![Vec::new()],
        Found::Directory(nodes) => volumes::files_under(&nodes),
        Found::Missing => return Err(Fail::NotFound),
    };
    match sink {
        Sink::Volume { volume, path: at } => {
            for relative in files {
                let full = joined(path, &relative);
                let pieces = source.read(civilization, &full).await?;
                volumes::write(civilization, volume, &joined(at, &relative), pieces).await?;
            }
            Ok(())
        }
        Sink::Opened { opened, path: at } => {
            for relative in files {
                let full = joined(path, &relative);
                let destination = joined(at, &relative);
                // Two containers on one provider, neither path under
                // a mount of the civilization's: the provider copies between
                // them, and nothing passes through here.
                let mut direct = None;
                if let Source::Opened(from) = source {
                    if from.provider().is_some() && from.provider() == opened.provider() {
                        if let Some(id) = opened.container() {
                            if from.mounts().mount_at(&full).await.is_none() && opened.mounts().mount_at(&destination).await.is_none() {
                                direct = Some((from, id));
                            }
                        }
                    }
                }
                if let Some((from, id)) = direct {
                    from.touch();
                    opened.touch();
                    from.transfer(full, id.to_string(), destination).await.map_err(Fail::Error)?;
                    continue;
                }
                let pieces = source.read(civilization, &full).await?;
                opened.touch();
                files::write(opened, &destination, pieces).await.map_err(Fail::Error)?;
            }
            Ok(())
        }
    }
}

/// `base` then `relative`.
fn joined(base: &[String], relative: &[String]) -> Vec<String> {
    let mut full = base.to_vec();
    full.extend_from_slice(relative);
    full
}
