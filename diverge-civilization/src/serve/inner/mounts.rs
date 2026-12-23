//! The volumes a container names in its mounts, checked: there, and
//! the caller allowed to mount them.

use diverge_sdk::civilization::endpoints::agents::create::client::request::{FuseMount, Provider};
use diverge_sdk::civilization::agent_log::Identity;
use diverge_sdk::civilization::endpoints::civilizations::CivilizationId;
use diverge_sdk::civilization::grant::civilizations::Over as CivilizationsOver;
use diverge_sdk::civilization::grant::volumes::Over;
use diverge_sdk::civilization::reference;
use diverge_sdk::provider::endpoints::volumes::Mode;
use diverge_sdk::provider::endpoints::volumes::list::server::response::Volume;
use sqlx::PgConnection;

use super::Mounted;
use crate::containers::capable;
use crate::civilization::Civilization;
use crate::judge::{self, Standing};
use crate::store::{self, volumes as volume_tags};
use crate::volumes::{self, Listed};

/// Why a mount's `overlay_disk` is not one its mode takes, in a
/// sentence, or `None` where it is. The rule, a volume mount's and a
/// FUSE mount's alike: the number is there exactly when the mode is
/// `ephemeral`, the one mode with a layer of its own — the bytes the
/// provider sets aside for what is written into the volume and
/// discarded after. An ephemeral mount with none reserves nothing it
/// could be held to, and any other mode's has nothing to reserve.
fn layered(name: &str, mode: Mode, overlay_disk: Option<u64>) -> Option<String> {
    match (mode, overlay_disk) {
        (Mode::Ephemeral, None) => Some(format!("the mount of the volume {name} is ephemeral and states no `overlay_disk`")),
        (Mode::Persistent | Mode::ReadOnly, Some(_)) => Some(format!("the mount of the volume {name} states an `overlay_disk`, which only an ephemeral mount has")),
        _ => None,
    }
}

/// Every volume named — in the pinned provider's volume mounts, and
/// by each cross-provider mount — must be one its provider lists, else
/// `Error`; one its provider's capabilities serve as the mount asks —
/// mounted, for the pinned provider's own; FUSE served, for a
/// cross-provider one; and the pinned provider making FUSE mounts
/// where any is named — else `Unsupported`, judged from the cached
/// info of every provider connected now; and reached by a `mount`
/// grant of the standing, else `Forbidden`: naming a volume in a
/// container's mounts takes `mount` over it, beside the grant over
/// the container.
///
/// Before any of it, every mount's `overlay_disk` is read against its
/// mode — [`layered`] — and one stated the wrong way round is `Error`:
/// that is the request's own shape, and nobody is asked about it.
///
/// A mount of a volume on ANOTHER civilization is none of that. It is
/// judged first, and by one thing: the record its `civilization` names must
/// exist, else `Error`, and the standing must hold `relay` over it —
/// the one permission to use a remote civilization — else `Forbidden`. A
/// `route` with no `civilization` is `Error`. Nothing of the other civilization's
/// is looked at: not its providers, not its volumes, not what its
/// providers serve. Whether it serves the volume to this civilization's
/// account is its own to judge, at the run's start.
///
/// With no `standing` nobody is judged, and no answer is `Forbidden`:
/// every grant above is passed over — `relay` over a remote civilization's
/// record, `mount` held at all, `mount` over each volume — and
/// everything else is checked as stated. That is a dependency
/// template's check, whose declaration is its image's and no
/// caller's.
pub async fn mounts(
    conn: &mut PgConnection,
    standing: Option<&Standing>,
    civilization: &Civilization,
    pinned: Option<&Provider>,
    file_mounts: &[FuseMount],
    directory_mounts: &[FuseMount],
) -> Result<Mounted, store::Error> {
    // The request's own shape, first.
    let stated = pinned.iter().flat_map(|provider| &provider.volume_mounts).map(|mount| (&mount.volume_name, mount.volume_mode, mount.overlay_disk));
    let served = file_mounts.iter().chain(directory_mounts).map(|mount| (&mount.volume_name, mount.volume_mode, mount.overlay_disk));
    for (name, mode, overlay_disk) in stated.chain(served) {
        if let Some(why) = layered(name, mode, overlay_disk) {
            return Ok(Mounted::Error(why));
        }
    }
    // The mounts of volumes on other civilizations, judged by `relay` over
    // each record named, once each.
    let mut records: Vec<CivilizationId> = Vec::new();
    for mount in file_mounts.iter().chain(directory_mounts) {
        let Some(id) = mount.civilization else {
            if !mount.route.is_empty() {
                return Ok(Mounted::Error(format!("the mount of the volume {} states a route and no civilization", mount.volume_name)));
            }
            continue;
        };
        if records.contains(&id) {
            continue;
        }
        records.push(id);
        let Some(record) = store::civilizations::by_id(conn, id, false).await? else {
            return Ok(Mounted::Error(format!("no remote civilization's record has the ID `{id}`")));
        };
        if let Some(standing) = standing {
            let reported = record.report(civilization.live.civilization_connections(record.id).await);
            if !judge::civilizations::over(standing, CivilizationsOver::Relay, &reported) {
                return Ok(Mounted::Forbidden);
            }
        }
    }
    // From here, this civilization's own volumes.
    let file_mounts: Vec<&FuseMount> = file_mounts.iter().filter(|mount| mount.civilization.is_none()).collect();
    let directory_mounts: Vec<&FuseMount> = directory_mounts.iter().filter(|mount| mount.civilization.is_none()).collect();
    let mut named: Vec<reference::Volume> = Vec::new();
    if let Some(provider) = pinned {
        for mount in &provider.volume_mounts {
            named.push(reference::Volume {
                provider: provider.identity.clone(),
                name: mount.volume_name.clone(),
            });
        }
    }
    for mount in file_mounts.iter().chain(&directory_mounts) {
        named.push(reference::Volume {
            provider: mount.provider.clone(),
            name: mount.volume_name.clone(),
        });
    }
    if named.is_empty() {
        return Ok(Mounted::Ok);
    }
    if standing.is_some_and(|standing| !judge::volumes::holds(standing, Over::Mount)) {
        return Ok(Mounted::Forbidden);
    }
    if let Some(provider) = pinned {
        let needs = capable::Needs {
            volume_modes: provider.volume_mounts.iter().map(|mount| mount.volume_mode).collect(),
            image: None,
            ..capable::Needs::default()
        };
        let lacked = civilization.live.capabilities(&provider.identity).await.and_then(|info| capable::check(&info, &needs).err());
        if let Some(what) = lacked {
            return Ok(Mounted::Unsupported(what));
        }
    }
    for mount in file_mounts.iter().chain(&directory_mounts) {
        let lacked = civilization.live.capabilities(&mount.provider).await.and_then(|info| capable::fuse_serve(&info, mount.volume_mode).err());
        if let Some(what) = lacked {
            return Ok(Mounted::Unsupported(format!("the volume {} cannot be served: {what}", mount.volume_name)));
        }
    }
    // One listing per provider named, since a listing is a scope
    // opened and stopped, and a container may name several volumes of
    // one provider.
    let mut listings: Vec<(Identity, Vec<Volume>)> = Vec::new();
    for volume in named {
        if !listings.iter().any(|(provider, _)| *provider == volume.provider) {
            match volumes::list(civilization, &volume.provider).await {
                Ok(listed) => listings.push((volume.provider.clone(), listed)),
                Err(error) => return Ok(Mounted::Error(format!("the volume {} could not be looked up: {error}", volume.name))),
            }
        }
        let found = listings
            .iter()
            .find(|(provider, _)| *provider == volume.provider)
            .and_then(|(_, listed)| listed.iter().find(|listed| listed.name == volume.name))
            .cloned();
        let Some(found) = found else {
            return Ok(Mounted::Error(format!("the provider lists no volume named {}", volume.name)));
        };
        let Some(standing) = standing else {
            continue;
        };
        let (agents, tools) = volumes::mounters(conn, &volume).await?;
        let tags = volume_tags::of_volume(conn, &volume).await?;
        let listed = Listed {
            provider: volume.provider.clone(),
            volume: found,
            agents,
            tools,
            tags,
        };
        if !judge::volumes::over(standing, Over::Mount, &listed) {
            return Ok(Mounted::Forbidden);
        }
    }
    Ok(Mounted::Ok)
}
