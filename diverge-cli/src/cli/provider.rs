//! One setting of the provider's document, read or written by itself:
//! its port, its identity, whom it accepts, whom it dials, the
//! registries it pulls from, where podman keeps its data, how much
//! its image cache may hold, whether it runs containers, the volumes
//! it provides and the stores it makes them in, its image Store, the
//! messages it relays, and where it serves what is exposed. Every one keeps the rules of
//! [`setting`](super::setting). They are the only way the CLI works
//! on `provider.yaml`: there is no `provider config`.

use std::path::{Path, PathBuf};

use diverge_provider::config::Config;
use diverge_provider::config::containers;
use diverge_provider::config::expose as expose_section;
use diverge_provider::config::images as images_section;
use diverge_provider::config::messages as messages_section;
use diverge_provider::config::outgoing;
use diverge_provider::config::volumes as volumes_section;
use diverge_provider::host::expose as exposing;
use diverge_provider::host::relocate;
use diverge_sdk::shared;

use super::Error;
use super::setting::{add, delete, hold, identities, line, number, read, set, write};
use crate::arguments::{Authorized, Bytes, Connections, Containers, Discovery, Expose, ExposePort, ExposeUrl, Fixed, FixedCommand, Identity, EphemeralFuse, ImageCacheDisk, Images, ImagesCapacity, ImagesPath, Incoming, Logging, Messages, Outgoing, Podman, Port, Rate, Registries, StoragePath, Stores, Switch, Volumes};
use crate::document::{self, Which};
use crate::lifecycle::Program;

/// `diverge provider port get|set`.
pub async fn port(root: &Path, action: Port) -> Result<(), Error> {
    match action {
        Port::Get => number(read::<Config>(root, Which::Provider).await?.port.into()).await,
        Port::Set { value } => {
            provider(root, |config| {
                config.port = value;
                Ok(())
            })
            .await
        }
    }
}

/// `diverge provider identity get|set`, by the rules of the daemon's
/// [`identity`](super::setting::identity): a `get` prints
/// `{"issuer":"…","subject":"…"}` or `null`; a `set` takes both the
/// issuer and the subject, writes the identity whole, and never makes
/// it absent.
pub async fn identity(root: &Path, action: Identity) -> Result<(), Error> {
    match action {
        Identity::Get => line(&read::<Config>(root, Which::Provider).await?.identity).await,
        Identity::Set { issuer, subject } => {
            provider(root, |config| {
                config.identity = Some(shared::Identity { issuer, subject });
                Ok(())
            })
            .await
        }
    }
}

/// `diverge provider incoming get|add|delete`: the list of identities
/// the provider accepts, `incoming`, as the daemon's `admins` is
/// worked on.
pub async fn incoming(root: &Path, action: Incoming) -> Result<(), Error> {
    match action {
        Incoming::Get => identities(&read::<Config>(root, Which::Provider).await?.incoming).await,
        Incoming::Add { issuer, subject } => {
            provider(root, |config| add("incoming", &mut config.incoming, shared::Identity { issuer, subject })).await
        }
        Incoming::Delete { index } => provider(root, |config| delete("incoming", &mut config.incoming, index)).await,
    }
}

/// `diverge provider outgoing get|add|delete`: the list of peers the
/// provider dials, `outgoing`, by these rules:
///
/// - A `get` prints every peer, one JSON line each, in the document's
///   order: `{"index":0,"address":"…","issuer":"…","subject":"…"}`,
///   the identity's two members beside the address and not beneath a
///   member of their own, as an `add` takes them.
/// - An `add` takes the address and the identity's issuer and
///   subject, all three, and puts the peer after the last. A peer the
///   list already has — the same address and the same identity — is
///   refused; the same identity at another address, or another
///   identity at the same address, is another peer.
/// - A `delete` takes the index.
pub async fn outgoing(root: &Path, action: Outgoing) -> Result<(), Error> {
    match action {
        Outgoing::Get => {
            let config = read::<Config>(root, Which::Provider).await?;
            let mut text = Vec::new();
            for (index, peer) in config.outgoing.iter().enumerate() {
                let line = serde_json::json!({
                    "index": index,
                    "address": peer.address,
                    "issuer": peer.identity.issuer,
                    "subject": peer.identity.subject,
                });
                serde_json::to_writer(&mut text, &line).map_err(document::Error::Json)?;
                text.push(b'\n');
            }
            write(text).await
        }
        Outgoing::Add { address, issuer, subject } => {
            provider(root, |config| {
                let identity = shared::Identity { issuer, subject };
                match config.outgoing.iter().position(|peer| peer.address == address && peer.identity == identity) {
                    Some(index) => {
                        Err(Error::Listed { list: "outgoing", item: format!("{identity}, at `{address}`,"), index })
                    }
                    None => {
                        config.outgoing.push(outgoing::Outgoing { address, identity });
                        Ok(())
                    }
                }
            })
            .await
        }
        Outgoing::Delete { index } => provider(root, |config| delete("outgoing", &mut config.outgoing, index)).await,
    }
}

/// `diverge provider containers …`: whether the provider runs
/// containers, and the settings of that. The `containers` section of
/// the document is the provider running containers, and the section
/// absent is it running none; so, by these rules:
///
/// - `enabled` prints `true` where the section is there and `false`
///   where it is not. It is answered whether the provider is running
///   or not.
/// - `enable` makes the section, with its defaults, where it is
///   absent. Where it is there, nothing is changed and nothing is
///   written: its settings are kept, never put back to their
///   defaults.
/// - `disable` removes the section. Its settings go with it, since
///   they are the section's and the document has nowhere else to
///   keep them: an `enable` after is the defaults again.
/// - A setting's `get` prints the number, or `null` where the section
///   is absent: the default is not printed, since nothing is in
///   effect. A switch's `enabled` — `memory_usage`, `disk_usage` —
///   prints `true` or `false`, or `null` the same way.
/// - A setting's `set` is refused where the section is absent,
///   [`Error::Disabled`]: it never enables containers by the way,
///   since a provider that runs containers needs podman and the
///   container proxy at its next start.
/// - `enable`, `disable` and a `set` each hold the provider's lock
///   and are refused while it runs, as every write is.
pub async fn containers(root: &Path, action: Containers) -> Result<(), Error> {
    match action {
        Containers::Enabled => line(&read::<Config>(root, Which::Provider).await?.containers.is_some()).await,
        Containers::Enable => {
            provider(root, |config| {
                config.containers.get_or_insert_with(containers::Containers::default);
                Ok(())
            })
            .await
        }
        Containers::Disable => {
            provider(root, |config| {
                config.containers = None;
                Ok(())
            })
            .await
        }
        Containers::ContainerOverlayDisk(action) => {
            bytes(root, action, |section| &mut section.container_overlay_disk).await
        }
        Containers::Memory(action) => bytes(root, action, |section| &mut section.memory).await,
        Containers::MemoryUsage(action) => switch(root, action, |section| &mut section.memory_usage).await,
        Containers::DiskUsage(action) => switch(root, action, |section| &mut section.disk_usage).await,
    }
}

/// One setting of the `containers` section that is on or off, read or
/// written: `of` is the setting in the section. As [`bytes`] is: read
/// as `null` where the section is absent, and a write refused there.
async fn switch(root: &Path, action: Switch, of: impl FnOnce(&mut containers::Containers) -> &mut bool) -> Result<(), Error> {
    let to = match action {
        Switch::Enabled => {
            let mut config = read::<Config>(root, Which::Provider).await?;
            return line(&config.containers.as_mut().map(|section| *of(section))).await;
        }
        Switch::Enable => true,
        Switch::Disable => false,
    };
    provider(root, |config| match &mut config.containers {
        Some(section) => {
            *of(section) = to;
            Ok(())
        }
        None => Err(Error::Disabled { section: "containers", program: Program::Provider }),
    })
    .await
}

/// One setting of the `containers` section that is a number of
/// bytes, read or written: `of` is the setting in the section. See
/// [`containers`] for the rules.
async fn bytes(root: &Path, action: Bytes, of: impl FnOnce(&mut containers::Containers) -> &mut u64) -> Result<(), Error> {
    match action {
        Bytes::Get => {
            let mut config = read::<Config>(root, Which::Provider).await?;
            line(&config.containers.as_mut().map(|section| *of(section))).await
        }
        Bytes::Set { value } => {
            provider(root, |config| match &mut config.containers {
                Some(section) => {
                    *of(section) = value;
                    Ok(())
                }
                None => Err(Error::Disabled { section: "containers", program: Program::Provider }),
            })
            .await
        }
    }
}

/// `diverge provider volumes …`: the `volumes` section, there or
/// not, and the fixed volumes in it. The section holds two lists —
/// the stores, and the fixed volumes — and the provider keeps
/// volumes when either holds something: a section with both empty
/// keeps none, as no section does. So, by these rules:
///
/// - `enabled` prints `true` where the section is there and `false`
///   where it is not. It says the section is there, and not that the
///   provider keeps volumes.
/// - `enable` makes the section, with both lists empty, where it is
///   absent; where it is there nothing is changed or written.
/// - `disable` removes the section, and both lists with it.
/// - `fixed get` prints each fixed volume as one JSON line with its
///   `index` first, in the document's order. An absent section is an
///   empty list: nothing is printed, and it is no error.
/// - `fixed add` puts the volume after the last. A name listed
///   already is refused, [`Error::Listed`]: a volume is asked for by
///   its name, and two of one name are one that cannot be reached.
///   The path is written as given, and nothing on disk is made or
///   looked at: the provider finds a path that is no directory at its
///   start.
/// - `fixed delete` takes the index, and removes the entry: the
///   directory and what is in it are left as they are.
/// - `fixed add` and `fixed delete` are refused where the section is
///   absent, [`Error::Disabled`]: neither makes the section by the
///   way.
/// - `enable`, `disable`, `fixed add` and `fixed delete` each hold
///   the provider's lock and are refused while it runs.
///
/// The stores are [`stores`]'s.
pub async fn volumes(root: &Path, action: Volumes) -> Result<(), Error> {
    let absent = || Error::Disabled { section: "volumes", program: Program::Provider };
    match action {
        Volumes::Enabled => line(&read::<Config>(root, Which::Provider).await?.volumes.is_some()).await,
        Volumes::Enable => {
            provider(root, |config| {
                config.volumes.get_or_insert_with(volumes_section::Volumes::default);
                Ok(())
            })
            .await
        }
        Volumes::Disable => {
            provider(root, |config| {
                config.volumes = None;
                Ok(())
            })
            .await
        }
        // `volumes ephemeral_fuse get|set|delete`: the one member, read
        // whole and written whole. A `get` prints it with its path
        // resolved as the provider resolves it, or `null`; a `set`
        // takes both the path and the capacity, and a capacity of `0`
        // is refused here as the provider refuses it at its start; a
        // `delete` turns it off — the member written as `null`, since
        // one left out is on at its defaults — and leaves the folder.
        Volumes::EphemeralFuse(EphemeralFuse::Get) => {
            let config = read::<Config>(root, Which::Provider).await?;
            let set = config.volumes.as_ref().and_then(|section| section.ephemeral_fuse.as_ref());
            line(&set.map(|set| {
                serde_json::json!({
                    "path": diverge_provider::config::resolve(root, &set.path),
                    "capacity": set.capacity,
                })
            }))
            .await
        }
        Volumes::EphemeralFuse(EphemeralFuse::Set { path, capacity }) => {
            if capacity == 0 {
                return Err(Error::Usage("a capacity of 0: the ephemeral FUSE serves would have no room"));
            }
            provider(root, |config| {
                let section = config.volumes.as_mut().ok_or_else(absent)?;
                section.ephemeral_fuse = Some(volumes_section::EphemeralFuse { path, capacity });
                Ok(())
            })
            .await
        }
        Volumes::EphemeralFuse(EphemeralFuse::Delete) => {
            provider(root, |config| {
                if let Some(section) = config.volumes.as_mut() {
                    section.ephemeral_fuse = None;
                }
                Ok(())
            })
            .await
        }
        Volumes::Fixed(action) => fixed(root, action).await,
        Volumes::Stores(action) => stores(root, action).await,
    }
}

/// The usage a `fixed` command of the list is refused with where it
/// was given a volume's index.
const FIXED_LISTWISE: &str = "`get`, `add` and `delete` work on the list of fixed volumes and take no volume's index before them: `diverge provider volumes fixed get`";

/// The usage a `fixed` command of one volume is refused with where it
/// was given no index.
const FIXED_ONE: &str = "name the fixed volume by its index first, as `diverge provider volumes fixed get` prints it: `diverge provider volumes fixed 0 authorized get`";

/// `diverge provider volumes fixed …`: the fixed volumes,
/// `volumes.fixed`, a list worked on as the CLI's daemons are — the
/// list with no index, one volume's setting with that volume's index
/// first. By these rules:
///
/// - `get` prints each fixed volume as one JSON line with its `index`
///   first and its `authorized` last, the string `all` or the list of
///   identities; an absent section is an empty list, and nothing is
///   printed.
/// - `add` puts the volume after the last, listed to every identity,
///   and refuses a name that is listed already. `delete` takes the
///   index, and removes the entry, never the directory.
/// - `<INDEX> authorized get` prints the one line `"all"`, or the
///   identities one line each with their own indexes.
/// - `<INDEX> authorized set all` lists the volume to every identity.
/// - `<INDEX> authorized add` puts the identity after the last and
///   refuses one listed already. Added to a volume listed to `all`,
///   it makes a list of that one identity: from then on the volume is
///   listed to nobody else.
/// - `<INDEX> authorized delete` takes the identity's index. The
///   last deleted leaves an empty list, as every list here may be
///   left, which lists the volume to nobody; a volume listed to `all`
///   has no list, and the delete is refused.
/// - A command of the list given an index, and a command of one
///   volume given none, is refused, [`Error::Usage`]; an index the
///   list does not reach is refused, [`Error::NoItem`].
/// - Every write is refused where the section is absent,
///   [`Error::Disabled`], and while the provider runs on the root.
async fn fixed(root: &Path, action: Fixed) -> Result<(), Error> {
    /// The volume at `at`, of a section that is there.
    fn one(config: &mut Config, at: usize) -> Result<&mut volumes_section::Fixed, Error> {
        let section = config.volumes.as_mut().ok_or(Error::Disabled { section: "volumes", program: Program::Provider })?;
        let count = section.fixed.len();
        section.fixed.get_mut(at).ok_or(Error::NoItem { list: "volumes.fixed", index: at, count })
    }
    let absent = || Error::Disabled { section: "volumes", program: Program::Provider };
    let Fixed { index, command } = action;
    let listwise = matches!(command, FixedCommand::Get | FixedCommand::Add { .. } | FixedCommand::Delete { .. });
    match (listwise, index) {
        (true, Some(_)) => return Err(Error::Usage(FIXED_LISTWISE)),
        (false, None) => return Err(Error::Usage(FIXED_ONE)),
        _ => {}
    }
    let at = index.unwrap_or_default();
    match command {
        FixedCommand::Get => {
            let config = read::<Config>(root, Which::Provider).await?;
            let mut text = Vec::new();
            for (index, fixed) in config.volumes.iter().flat_map(|section| &section.fixed).enumerate() {
                let line = serde_json::json!({
                    "index": index,
                    "name": fixed.name,
                    "path": fixed.path,
                    "bytes": fixed.bytes,
                    "mode": fixed.mode,
                    "authorized": fixed.authorized,
                });
                serde_json::to_writer(&mut text, &line).map_err(document::Error::Json)?;
                text.push(b'\n');
            }
            write(text).await
        }
        FixedCommand::Add { name, path, bytes, mode } => {
            provider(root, |config| {
                let section = config.volumes.as_mut().ok_or_else(absent)?;
                if let Some(index) = section.fixed.iter().position(|fixed| fixed.name == name) {
                    return Err(Error::Listed { list: "volumes.fixed", item: format!("a volume named `{name}`"), index });
                }
                section.fixed.push(volumes_section::Fixed { name, path, bytes, mode, authorized: volumes_section::Authorized::All });
                Ok(())
            })
            .await
        }
        FixedCommand::Delete { index } => {
            provider(root, |config| {
                let section = config.volumes.as_mut().ok_or_else(absent)?;
                delete("volumes.fixed", &mut section.fixed, index)
            })
            .await
        }
        FixedCommand::Authorized(Authorized::Get) => {
            let mut config = read::<Config>(root, Which::Provider).await?;
            match &one(&mut config, at)?.authorized {
                volumes_section::Authorized::All => line(&"all").await,
                volumes_section::Authorized::Identities(list) => identities(list).await,
            }
        }
        FixedCommand::Authorized(Authorized::Set { .. }) => {
            provider(root, |config| {
                one(config, at)?.authorized = volumes_section::Authorized::All;
                Ok(())
            })
            .await
        }
        FixedCommand::Authorized(Authorized::Add { issuer, subject }) => {
            provider(root, |config| {
                let fixed = one(config, at)?;
                let identity = shared::Identity { issuer, subject };
                match &mut fixed.authorized {
                    volumes_section::Authorized::Identities(list) => add("volumes.fixed.authorized", list, identity),
                    all => {
                        *all = volumes_section::Authorized::Identities(vec![identity]);
                        Ok(())
                    }
                }
            })
            .await
        }
        FixedCommand::Authorized(Authorized::Delete { index }) => {
            provider(root, |config| match &mut one(config, at)?.authorized {
                volumes_section::Authorized::Identities(list) => delete("volumes.fixed.authorized", list, index),
                volumes_section::Authorized::All => Err(Error::Usage("the volume is listed to `all`, and has no list of identities to delete from: add the identities it is to be listed to")),
            })
            .await
        }
    }
}

/// `diverge provider volumes stores get|capacity_used|add|edit|delete`: the places
/// a volume may be created in, `volumes.stores`. A store is a folder
/// that holds every volume made in it, each an image file that
/// reserves far more than it takes; so the list is worked on as the
/// others are, and beyond them an entry's path is the folder's, by
/// these rules:
///
/// - `get` prints each store as one JSON line with its `index`
///   first; an absent section is an empty list, and nothing is
///   printed.
/// - `add` puts the store after the last, and nothing on disk is
///   made: the provider makes the folder at its start. A path that is
///   a store's already is refused, the two compared resolved.
/// - `capacity_used` prints, for each store, its capacity, what the
///   volumes in it reserve — `used`, the sum of their sizes, read
///   from the store's folder as the provider reads it — and the
///   difference, `free`. A volume reserves its whole size however
///   little it holds, so `used` is not what the folder takes on
///   disk. It is answered whether the provider is running or not.
/// - `edit` changes the capacity, the path, or both. A capacity less
///   than what the store's volumes reserve now is refused,
///   [`Error::Capacity`], before anything is moved or written: the
///   provider would otherwise start on a store already over its
///   capacity. Any other is written as given. A path that resolves to another folder MOVES
///   the store before anything is written — see
///   [`relocate::folder`]: a rename where one filesystem holds both,
///   so that nothing is copied however much is there; a copy, checked,
///   with the old folder deleted only once the new path is written,
///   where two do. If the move fails nothing is left moved and
///   nothing is written; if the write fails the store is carried
///   back. A path that is another store's is refused.
/// - `delete` deletes the store's folder and every volume in it, and
///   then its entry: the folder first, so that an entry is never gone
///   with its volumes left behind. A folder that will not be deleted
///   is the error, and nothing is written.
/// - Before a store is moved or deleted, nothing may hold an image in
///   it: see [`relocate::released`]. The provider's machine is
///   stopped where it runs; on Linux a mount left under the
///   provider's `run/mounts/` is refused.
/// - `add`, `edit` and `delete` are refused where the section is
///   absent, [`Error::Disabled`], and each holds the provider's lock
///   from its first step to its last.
async fn stores(root: &Path, action: Stores) -> Result<(), Error> {
    let absent = || Error::Disabled { section: "volumes", program: Program::Provider };
    let place = |path: &Path| absolute(&diverge_provider::config::resolve(root, path));
    let given = |path: PathBuf| if path.is_absolute() { absolute(&path) } else { Ok(path) };
    match action {
        Stores::Get => {
            let config = read::<Config>(root, Which::Provider).await?;
            let mut text = Vec::new();
            for (index, store) in config.volumes.iter().flat_map(|section| &section.stores).enumerate() {
                let line = serde_json::json!({"index": index, "path": store.path, "capacity": store.capacity});
                serde_json::to_writer(&mut text, &line).map_err(document::Error::Json)?;
                text.push(b'\n');
            }
            write(text).await
        }
        Stores::CapacityUsed => {
            let config = read::<Config>(root, Which::Provider).await?;
            let mut text = Vec::new();
            for (index, store) in config.volumes.iter().flat_map(|section| &section.stores).enumerate() {
                let used = diverge_provider::host::volume_manager::reserved(&place(&store.path)?).await;
                let line = serde_json::json!({
                    "index": index,
                    "capacity": store.capacity,
                    "used": used,
                    "free": store.capacity.saturating_sub(used),
                });
                serde_json::to_writer(&mut text, &line).map_err(document::Error::Json)?;
                text.push(b'\n');
            }
            write(text).await
        }
        Stores::Add { path, capacity } => {
            let path = given(path)?;
            let resolved = place(&path)?;
            let mut listed = None;
            let config = read::<Config>(root, Which::Provider).await?;
            for (index, store) in config.volumes.iter().flat_map(|section| &section.stores).enumerate() {
                if place(&store.path)? == resolved {
                    listed = Some(index);
                }
            }
            provider(root, |config| {
                let section = config.volumes.as_mut().ok_or_else(absent)?;
                if let Some(index) = listed {
                    return Err(Error::Listed { list: "volumes.stores", item: format!("`{}`", resolved.display()), index });
                }
                section.stores.push(volumes_section::Store { path, capacity });
                Ok(())
            })
            .await
        }
        Stores::Edit { index, path, capacity } => {
            let held = hold(root, Program::Provider).await?;
            let mut config = read::<Config>(root, Which::Provider).await?;
            let count = config.volumes.as_ref().ok_or_else(absent)?.stores.len();
            if index >= count {
                return Err(Error::NoItem { list: "volumes.stores", index, count });
            }
            let old = place(&config.volumes.as_ref().ok_or_else(absent)?.stores[index].path)?;
            // Before anything is moved: a capacity under what the
            // store's volumes reserve is refused with nothing done.
            if let Some(capacity) = capacity {
                let used = diverge_provider::host::volume_manager::reserved(&old).await;
                if capacity < used {
                    return Err(Error::Capacity { holder: format!("the volumes in store {index} reserve"), capacity, used });
                }
            }
            let mut carried = None;
            let mut written = None;
            if let Some(path) = path {
                let path = given(path)?;
                let new = place(&path)?;
                for (other, store) in config.volumes.iter().flat_map(|section| &section.stores).enumerate() {
                    if other != index && place(&store.path)? == new {
                        return Err(Error::Listed { list: "volumes.stores", item: format!("`{}`", new.display()), index: other });
                    }
                }
                if new != old {
                    released(root, &config).await?;
                    carried = Some(relocate::folder(&old, &new).await.map_err(Error::Relocate)?);
                }
                written = Some(path);
            }
            let section = config.volumes.as_mut().ok_or_else(absent)?;
            if let Some(path) = written {
                section.stores[index].path = path;
            }
            if let Some(capacity) = capacity {
                section.stores[index].capacity = capacity;
            }
            let stored = match serde_yaml_ng::to_string(&config) {
                Ok(yaml) => document::write(root, Which::Provider, &yaml).await,
                Err(error) => Err(document::Error::Serialize(error)),
            };
            if let Err(error) = stored {
                if let Some(carried) = carried {
                    carried.undo().await;
                }
                return Err(error.into());
            }
            if let Some(carried) = carried {
                carried.finish().await.map_err(Error::Leftover)?;
            }
            drop(held);
            Ok(())
        }
        Stores::Delete { index } => {
            let held = hold(root, Program::Provider).await?;
            let mut config = read::<Config>(root, Which::Provider).await?;
            let section = config.volumes.as_ref().ok_or_else(absent)?;
            if index >= section.stores.len() {
                return Err(Error::NoItem { list: "volumes.stores", index, count: section.stores.len() });
            }
            let folder = place(&section.stores[index].path)?;
            released(root, &config).await?;
            relocate::remove(&folder).await.map_err(Error::Wipe)?;
            config.volumes.as_mut().ok_or_else(absent)?.stores.remove(index);
            let yaml = serde_yaml_ng::to_string(&config).map_err(document::Error::Serialize)?;
            document::write(root, Which::Provider, &yaml).await?;
            drop(held);
            Ok(())
        }
    }
}

/// `diverge provider messages …`: whether the provider relays direct
/// messages between the identities connected to it, and at what
/// rate. The `messages` section is the provider relaying them, as
/// `containers` is it running containers, by the same rules:
///
/// - `enabled` prints `true` where the section is there.
/// - `enable` makes the section with its defaults, thirty messages in
///   every sixty seconds, where it is absent; where it is there
///   nothing is changed or written.
/// - `disable` removes the section, and the rate with it.
/// - `messages get` and `seconds get` each print the number, or
///   `null` where the section is absent.
/// - `messages set` and `seconds set` each write the number, which
///   is `1` or more — the command line refuses a `0`, as the document
///   does — and are refused where the section is absent,
///   [`Error::Disabled`].
/// - `enable`, `disable` and a `set` each hold the provider's lock
///   and are refused while it runs.
pub async fn messages(root: &Path, action: Messages) -> Result<(), Error> {
    match action {
        Messages::Enabled => line(&read::<Config>(root, Which::Provider).await?.messages.is_some()).await,
        Messages::Enable => {
            provider(root, |config| {
                config.messages.get_or_insert_with(messages_section::Messages::default);
                Ok(())
            })
            .await
        }
        Messages::Disable => {
            provider(root, |config| {
                config.messages = None;
                Ok(())
            })
            .await
        }
        Messages::Messages(action) => rate(root, action, |section| &mut section.messages).await,
        Messages::Seconds(action) => rate(root, action, |section| &mut section.seconds).await,
    }
}

/// One of the two numbers of the `messages` section, read or
/// written: `of` is the number in the section. See [`messages`].
async fn rate(
    root: &Path,
    action: Rate,
    of: impl FnOnce(&mut messages_section::Messages) -> &mut std::num::NonZeroU32,
) -> Result<(), Error> {
    match action {
        Rate::Get => {
            let mut config = read::<Config>(root, Which::Provider).await?;
            line(&config.messages.as_mut().map(|section| *of(section))).await
        }
        Rate::Set { value } => {
            provider(root, |config| match &mut config.messages {
                Some(section) => {
                    *of(section) = value;
                    Ok(())
                }
                None => Err(Error::Disabled { section: "messages", program: Program::Provider }),
            })
            .await
        }
    }
}

/// What is wrong with an `expose` URL that ends with `/`.
const EXPOSE_SLASH: &str = "the URL ends with `/`, which an expose URL does not: write it without the trailing slash";

/// What is wrong with any other `expose` URL the provider does not
/// take.
const EXPOSE_URL: &str = "the URL is not an http or https URL with a host and with no user, query or fragment";

/// What is wrong with an `expose` port that is the provider's own.
const EXPOSE_PORT: &str = "the port is the provider's own port, which exposures are not served on";

/// `diverge provider expose …`: whether the provider serves, to the
/// public, what the identities connected to it expose, and where. The
/// `expose` section is the provider serving exposures, as `messages`
/// is it relaying messages, by the same rules:
///
/// - `enabled` prints `true` where the section is there.
/// - `enable` makes the section with its defaults, the URL
///   `http://localhost` and the port `80`, where it is absent; where
///   it is there nothing is changed or written.
/// - `disable` removes the section, and the URL and the port with it.
/// - `url get` and `port get` each print the setting, or `null` where
///   the section is absent.
/// - `url set` and `port set` each write the setting, and are refused
///   where the section is absent, [`Error::Disabled`].
/// - A URL a `set` writes is one [`exposing::address`] reads — which
///   refuses one that ends with `/`, naming that — and a
///   port one is not the provider's own `port`: what the provider
///   checks at its start is checked before it is written, and one
///   that fails is refused, [`Error::Value`]. An `enable` writes the
///   defaults unchecked, and a later `port set` of the provider's own
///   port is not checked against the expose port: the provider
///   refuses to start on the two being one.
/// - `enable`, `disable` and a `set` each hold the provider's lock
///   and are refused while it runs.
pub async fn expose(root: &Path, action: Expose) -> Result<(), Error> {
    match action {
        Expose::Enabled => line(&read::<Config>(root, Which::Provider).await?.expose.is_some()).await,
        Expose::Enable => {
            provider(root, |config| {
                config.expose.get_or_insert_with(expose_section::Expose::default);
                Ok(())
            })
            .await
        }
        Expose::Disable => {
            provider(root, |config| {
                config.expose = None;
                Ok(())
            })
            .await
        }
        Expose::Url(ExposeUrl::Get) => line(&read::<Config>(root, Which::Provider).await?.expose.map(|section| section.url)).await,
        Expose::Url(ExposeUrl::Set { value }) => {
            provider(root, |config| {
                let own = config.port;
                match &mut config.expose {
                    Some(section) => {
                        exposed(own, &value, section.port)?;
                        section.url = value;
                        Ok(())
                    }
                    None => Err(Error::Disabled { section: "expose", program: Program::Provider }),
                }
            })
            .await
        }
        Expose::Port(ExposePort::Get) => line(&read::<Config>(root, Which::Provider).await?.expose.map(|section| section.port)).await,
        Expose::Port(ExposePort::Set { value }) => {
            provider(root, |config| {
                let own = config.port;
                match &mut config.expose {
                    Some(section) => {
                        exposed(own, &section.url, value)?;
                        section.port = value;
                        Ok(())
                    }
                    None => Err(Error::Disabled { section: "expose", program: Program::Provider }),
                }
            })
            .await
        }
    }
}

/// Whether `url` and `port` are an `expose` section the provider
/// whose own port is `own` starts with: see [`expose`].
fn exposed(own: u16, url: &str, port: u16) -> Result<(), Error> {
    match exposing::address(url) {
        Ok(_) => {}
        Err(exposing::Refused::Slash) => return Err(Error::Value(EXPOSE_SLASH)),
        Err(exposing::Refused::Form) => return Err(Error::Value(EXPOSE_URL)),
    }
    if port == own {
        return Err(Error::Value(EXPOSE_PORT));
    }
    Ok(())
}

/// `diverge provider images …`: whether the provider keeps a Store,
/// where, and how much it may hold. The `images` section is the
/// provider keeping one, as `containers` is it running containers;
/// its path is a folder, worked on as podman's storage path is; and
/// its capacity is held to what the Store holds, as a volume store's
/// is. By these rules:
///
/// - `enabled` prints `true` where the section is there.
/// - `enable` makes the section, with its defaults — the path
///   `provider/images`, a capacity of 32 GiB — where it is absent.
///   Where it is there, nothing is changed and nothing is written:
///   its settings are kept, never put back to their defaults.
///   Nothing on disk is made: the provider makes the folder at its
///   start.
/// - `disable` removes the section. The folder and what is in it are
///   left: a later `enable` with the same path finds the Store as it
///   was.
/// - `path get` prints the path resolved, or `null` where the
///   section is absent.
/// - `path set` moves the Store before it writes the path — see
///   [`relocate::folder`] — by a rename where one filesystem holds
///   both paths and by a checked copy, its source deleted only once
///   the path is written, where two do; all or nothing, and taken up
///   again where it was cut short. With `--no-transfer` the path is
///   written and nothing is moved or deleted.
/// - `path delete` deletes the Store's folder and every image in it,
///   and writes nothing: the section and its path stay, and the
///   provider makes an empty Store there at its next start.
/// - `capacity get` prints the number, or `null` where the section
///   is absent. `capacity set` is refused where the number is less
///   than what the images clients own take, [`Error::Capacity`]: a
///   Store evicts nothing that is owned, so it would start over its
///   capacity. What is only cached does not count: the provider
///   removes it whenever room is needed.
/// - `capacity_used` prints the capacity, `used` — the bytes the
///   owned images take, each blob counted once — `cached` — the
///   bytes kept besides — and `free`, the capacity less `used`; or
///   `null` where the section is absent. Read from the Store's
///   folder as the provider reads it.
/// - A setting's `set`, and `path delete`, are refused where the
///   section is absent, [`Error::Disabled`]. Every write holds the
///   provider's lock from its first step to its last.
/// - Before the Store is moved or deleted the provider's machine is
///   stopped where it runs: see [`relocate::released`].
pub async fn images(root: &Path, action: Images) -> Result<(), Error> {
    let absent = || Error::Disabled { section: "images", program: Program::Provider };
    let place = |path: &Path| absolute(&diverge_provider::config::resolve(root, path));
    let given = |path: PathBuf| if path.is_absolute() { absolute(&path) } else { Ok(path) };
    match action {
        Images::Enabled => line(&read::<Config>(root, Which::Provider).await?.images.is_some()).await,
        Images::Enable => {
            provider(root, |config| {
                config.images.get_or_insert_with(images_section::Images::default);
                Ok(())
            })
            .await
        }
        Images::Disable => {
            provider(root, |config| {
                config.images = None;
                Ok(())
            })
            .await
        }
        Images::Path(ImagesPath::Get) => {
            let config = read::<Config>(root, Which::Provider).await?;
            match &config.images {
                Some(section) => write(format!("{}\n", place(&section.path)?.display()).into_bytes()).await,
                None => line(&serde_json::Value::Null).await,
            }
        }
        Images::Path(ImagesPath::Set { path, no_transfer }) => {
            let held = hold(root, Program::Provider).await?;
            let mut config = read::<Config>(root, Which::Provider).await?;
            let old = place(&config.images.as_ref().ok_or_else(absent)?.path)?;
            let written = given(path)?;
            let new = place(&written)?;
            let carried = if old == new || no_transfer {
                None
            } else {
                released(root, &config).await?;
                Some(relocate::folder(&old, &new).await.map_err(Error::Relocate)?)
            };
            config.images.as_mut().ok_or_else(absent)?.path = written;
            let stored = match serde_yaml_ng::to_string(&config) {
                Ok(yaml) => document::write(root, Which::Provider, &yaml).await,
                Err(error) => Err(document::Error::Serialize(error)),
            };
            if let Err(error) = stored {
                if let Some(carried) = carried {
                    carried.undo().await;
                }
                return Err(error.into());
            }
            if let Some(carried) = carried {
                carried.finish().await.map_err(Error::Leftover)?;
            }
            drop(held);
            Ok(())
        }
        Images::Path(ImagesPath::Delete) => {
            let held = hold(root, Program::Provider).await?;
            let config = read::<Config>(root, Which::Provider).await?;
            let folder = place(&config.images.as_ref().ok_or_else(absent)?.path)?;
            released(root, &config).await?;
            relocate::remove(&folder).await.map_err(Error::Wipe)?;
            drop(held);
            Ok(())
        }
        Images::Capacity(ImagesCapacity::Get) => {
            line(&read::<Config>(root, Which::Provider).await?.images.map(|section| section.capacity)).await
        }
        Images::Capacity(ImagesCapacity::Set { value }) => {
            let held = hold(root, Program::Provider).await?;
            let mut config = read::<Config>(root, Which::Provider).await?;
            let folder = place(&config.images.as_ref().ok_or_else(absent)?.path)?;
            let (used, _) = kept(&folder).await?;
            if value < used {
                return Err(Error::Capacity { holder: "the images clients own in the Store take".to_string(), capacity: value, used });
            }
            config.images.as_mut().ok_or_else(absent)?.capacity = value;
            let yaml = serde_yaml_ng::to_string(&config).map_err(document::Error::Serialize)?;
            document::write(root, Which::Provider, &yaml).await?;
            drop(held);
            Ok(())
        }
        Images::CapacityUsed => {
            let config = read::<Config>(root, Which::Provider).await?;
            let Some(section) = &config.images else {
                return line(&serde_json::Value::Null).await;
            };
            let (used, cached) = kept(&place(&section.path)?).await?;
            line(&serde_json::json!({
                "capacity": section.capacity,
                "used": used,
                "cached": cached,
                "free": section.capacity.saturating_sub(used),
            }))
            .await
        }
    }
}

/// What the Store in `folder` holds, in bytes: what the images
/// clients own take, and what is kept besides. Asked of the
/// provider's own [`Store`](diverge_provider::host::image_manager::Store),
/// opened on the folder with no provider running: every blob once,
/// and of those the ones an ownership record reaches. A folder that
/// is not there holds nothing.
async fn kept(folder: &Path) -> Result<(u64, u64), Error> {
    use diverge_provider::host::image_manager::Store;
    // A capacity that nothing passes, so that the room left says what
    // is owned by what it lacks.
    let store = Store::new(&images_section::Images { path: folder.to_path_buf(), capacity: u64::MAX });
    let every = store.used().await.map_err(|error| Error::Measure(error.to_string()))?;
    let room = store.room().await.map_err(|error| Error::Measure(error.to_string()))?;
    let owned = u64::MAX - room;
    Ok((owned, every.saturating_sub(owned)))
}

/// Nothing holding an image of any store, before one is moved or
/// deleted: see [`relocate::released`]. The machine is the one kept
/// under the provider's `podman.storage_path`, where the provider
/// uses podman; the mounts are those under `<root>/provider/run/mounts`.
async fn released(root: &Path, config: &Config) -> Result<(), Error> {
    let storage = match config.podman_in_use() {
        true => Some(absolute(&diverge_provider::config::resolve(root, &config.podman.storage_path))?),
        false => None,
    };
    let mounts = root.join("provider").join("run").join("mounts");
    relocate::released(storage.as_deref(), &mounts).await.map_err(Error::Relocate)
}

/// `diverge provider podman …`: the settings of the `podman` section,
/// each named as the section names it.
pub async fn podman(root: &Path, action: Podman) -> Result<(), Error> {
    match action {
        Podman::Registries(action) => registries(root, action).await,
        Podman::StoragePath(action) => storage_path(root, action).await,
        Podman::ImageCacheDisk(action) => image_cache_disk(root, action).await,
    }
}

/// `diverge provider podman registries get|add|delete`: the list of
/// registries the provider pulls from, `podman.registries`, by these
/// rules:
///
/// - A `get` prints every registry, one JSON line each, in the
///   document's order: `{"index":0,"host":"docker.io"}`. A document
///   with no `podman` section, or none of its `registries`, has the
///   default three, and those are what is printed.
/// - An `add` takes the host and puts it after the last, and refuses
///   one listed already. The host is written as given: that it is a
///   host, with no scheme and no path, is not asked here.
/// - A `delete` takes the index. Deleting the last registry leaves
///   the list empty, which is written as empty and is not the default
///   three.
/// - The list is read by a provider that uses podman, one with a
///   `containers` or an `images` section, and by no other; it is
///   written here either way.
async fn registries(root: &Path, action: Registries) -> Result<(), Error> {
    match action {
        Registries::Get => {
            let config = read::<Config>(root, Which::Provider).await?;
            let mut text = Vec::new();
            for (index, host) in config.podman.registries.iter().enumerate() {
                let line = serde_json::json!({"index": index, "host": host});
                serde_json::to_writer(&mut text, &line).map_err(document::Error::Json)?;
                text.push(b'\n');
            }
            write(text).await
        }
        Registries::Add { host } => {
            provider(root, |config| add("podman.registries", &mut config.podman.registries, host)).await
        }
        Registries::Delete { index } => {
            provider(root, |config| delete("podman.registries", &mut config.podman.registries, index)).await
        }
    }
}

/// `diverge provider podman image_cache_disk get|set`: the most
/// podman's image cache may hold, `podman.image_cache_disk`, in
/// bytes. A `get` prints the number the provider runs with, the
/// default where the document has none. A `set` writes it as given:
/// nothing in the cache is removed here, and a cache already over a
/// smaller number is trimmed by the provider at its next deploy, as
/// it trims at every one. The number is read by a provider that uses
/// podman, and written here either way.
async fn image_cache_disk(root: &Path, action: ImageCacheDisk) -> Result<(), Error> {
    match action {
        ImageCacheDisk::Get => number(read::<Config>(root, Which::Provider).await?.podman.image_cache_disk).await,
        ImageCacheDisk::Set { value } => {
            provider(root, |config| {
                config.podman.image_cache_disk = value;
                Ok(())
            })
            .await
        }
    }
}

/// `diverge provider podman storage_path get|set|delete`: where podman
/// keeps its data, `podman.storage_path`, by these rules:
///
/// - A `get` prints the path as the provider takes it: absolute, a
///   relative one joined onto the root. One line, the path as it is
///   and not as JSON.
/// - A `set` holds the provider's lock from its first step to its
///   last — see [`hold`] — so it is refused while the provider runs,
///   and the provider cannot start while podman's data is between two
///   places.
/// - The path is written as it was given where it is relative, and
///   made absolute and plain where it is absolute. The old path and
///   the new are compared resolved; the same one is written and
///   nothing is moved.
/// - Without `--no-transfer`, podman's data is carried from the old
///   path to the new before anything is written — see
///   [`relocate`] for how, on each host. If it cannot be, nothing is
///   left moved and the path is not written: [`Error::Relocate`].
///   A provider that uses no podman — neither a `containers` section
///   nor an `images` section — keeps nothing there, and nothing is
///   carried.
/// - Then the path is written. If the write fails, the data is
///   carried back.
/// - Then the transfer is let go of: where the two paths are on
///   different filesystems the data was copied, and the old copy is
///   deleted only now. A copy that will not be deleted is
///   [`Error::Leftover`], with the data at the new path and the path
///   written.
/// - With `--no-transfer` nothing is moved or deleted. On Windows it
///   is refused while podman still holds the old path's machine: the
///   provider would refuse to start beside it.
/// - A `delete` holds the provider's lock as a `set` does, and then
///   deletes everything podman keeps at the path and everything
///   outside it that names it — see [`relocate::wipe`] — so that the
///   provider starts on the path as on one never used. The path is
///   not changed, and a provider that uses no podman has its folder
///   deleted all the same, if it has one. It is how a path is changed
///   with nothing carried on Windows: the old path's data deleted
///   first, then a `set --no-transfer`.
/// - Nothing is printed.
async fn storage_path(root: &Path, action: StoragePath) -> Result<(), Error> {
    match action {
        StoragePath::Get => {
            let config = read::<Config>(root, Which::Provider).await?;
            let path = absolute(&diverge_provider::config::resolve(root, &config.podman.storage_path))?;
            write(format!("{}\n", path.display()).into_bytes()).await
        }
        StoragePath::Set { path, no_transfer } => {
            let held = hold(root, Program::Provider).await?;
            let mut config = read::<Config>(root, Which::Provider).await?;
            let old = absolute(&diverge_provider::config::resolve(root, &config.podman.storage_path))?;
            let written = if path.is_absolute() { absolute(&path)? } else { path };
            let new = absolute(&diverge_provider::config::resolve(root, &written))?;
            let carried = if old == new || !config.podman_in_use() {
                None
            } else if no_transfer {
                #[cfg(windows)]
                relocate::machine::blocked(&old).await.map_err(Error::Relocate)?;
                None
            } else {
                Some(relocate::transfer(&old, &new).await.map_err(Error::Relocate)?)
            };
            config.podman.storage_path = written;
            let stored = match serde_yaml_ng::to_string(&config) {
                Ok(yaml) => document::write(root, Which::Provider, &yaml).await,
                Err(error) => Err(document::Error::Serialize(error)),
            };
            if let Err(error) = stored {
                if let Some(carried) = carried {
                    carried.undo().await;
                }
                return Err(error.into());
            }
            if let Some(carried) = carried {
                carried.finish().await.map_err(Error::Leftover)?;
            }
            drop(held);
            Ok(())
        }
        StoragePath::Delete => {
            let held = hold(root, Program::Provider).await?;
            let config = read::<Config>(root, Which::Provider).await?;
            let path = absolute(&diverge_provider::config::resolve(root, &config.podman.storage_path))?;
            relocate::wipe(&path).await.map_err(Error::Wipe)?;
            drop(held);
            Ok(())
        }
    }
}

/// `path` made absolute and plain, without asking the filesystem:
/// against the working directory where it is relative, its `.` and
/// separators put right.
fn absolute(path: &Path) -> Result<PathBuf, Error> {
    std::path::absolute(path).map_err(Error::Path)
}

/// A write to the provider's document: see
/// [`set`](super::setting::set).
async fn provider(root: &Path, change: impl FnOnce(&mut Config) -> Result<(), Error>) -> Result<(), Error> {
    set(root, Program::Provider, Which::Provider, change).await
}

/// `provider logging enabled|enable|disable`: the one boolean, read as
/// it is in effect — `true` where it was never written — and written
/// whole. `enable` and `disable` hold the provider's lock and are
/// refused while it runs.
pub async fn logging(root: &Path, action: Logging) -> Result<(), Error> {
    match action {
        Logging::Enabled => line(&read::<Config>(root, Which::Provider).await?.logging).await,
        Logging::Enable => {
            provider(root, |config| {
                config.logging = true;
                Ok(())
            })
            .await
        }
        Logging::Disable => {
            provider(root, |config| {
                config.logging = false;
                Ok(())
            })
            .await
        }
    }
}

/// `provider discovery enabled|enable|disable`: the one boolean, read
/// as it is in effect — `true` where it was never written — and
/// written whole, as [`logging`] is. `enable` and `disable` hold the
/// provider's lock and are refused while it runs.
pub async fn discovery(root: &Path, action: Discovery) -> Result<(), Error> {
    match action {
        Discovery::Enabled => line(&read::<Config>(root, Which::Provider).await?.discovery).await,
        Discovery::Enable => {
            provider(root, |config| {
                config.discovery = true;
                Ok(())
            })
            .await
        }
        Discovery::Disable => {
            provider(root, |config| {
                config.discovery = false;
                Ok(())
            })
            .await
        }
    }
}

/// `provider connections enabled|enable|disable`: the one boolean,
/// read and written as [`discovery`] is.
pub async fn connections(root: &Path, action: Connections) -> Result<(), Error> {
    match action {
        Connections::Enabled => line(&read::<Config>(root, Which::Provider).await?.connections).await,
        Connections::Enable => {
            provider(root, |config| {
                config.connections = true;
                Ok(())
            })
            .await
        }
        Connections::Disable => {
            provider(root, |config| {
                config.connections = false;
                Ok(())
            })
            .await
        }
    }
}
