//! The request a run is: the template and the record's mounts, a
//! lazy dependency's template and the agent's paths, or a
//! eager tool's template alone, as the provider protocol states a
//! container.

use diverge_sdk::daemon::endpoints::agents::create::client::request::VolumeMount;
use diverge_sdk::daemon::endpoints::agents::create::client::request::Image as TemplateImage;
use diverge_sdk::daemon::key;
use diverge_sdk::daemon::template::Template;
use diverge_sdk::shared::containers::dependencies;
use diverge_sdk::shared::containers::request;

use super::fuse::Mounts;

/// The container to run: the template's image and arguments, the
/// `limits` — its memory and its disk, as
/// [`images::limits`](super::images::limits) sums what the image
/// needs and what the template adds — with the template's id and the
/// record's `index` among the records made from it, which
/// the container is told at its registration; the volumes of the provider in effect as the template and the record name
/// them — a mount states which mode it means the volume to have,
/// which the provider holds the volume to, refusing the run for one
/// in another mode; and every FUSE mount under the id the daemon
/// serves it by.
pub async fn container<T>(template_id: &str, index: u64, template: &Template<T>, (memory, disk): (u64, u64), volumes: &[VolumeMount], mounts: &Mounts) -> request::Container {
    let (fuse_file_mounts, fuse_directory_mounts) = mounts.lists().await;
    request::Container {
        image: image(&template.image),
        template: template_id.to_string(),
        which: request::Which::Index(index),
        memory,
        disk,
        volume_mounts: volumes
            .iter()
            .map(|mount| request::VolumeMount {
                volume_name: mount.volume_name.clone(),
                volume_relative_path: mount.volume_relative_path.clone(),
                mode: mount.volume_mode,
                overlay_disk: mount.overlay_disk,
                container_path: mount.container_path.clone(),
            })
            .collect(),
        fuse_file_mounts,
        fuse_directory_mounts,
        arguments: template.arguments.clone(),
    }
}

/// The container a lazy dependency of one agent is: its template's image
/// and arguments, the `limits`, with the template's id and the tool's
/// `owner`, which the container is told at its registration, no volume — a
/// dependency names none — and every mount of the agent's paths under
/// the id the daemon serves it by.
pub async fn dependency(template_id: &str, owner: key::Owner, template: &dependencies::Template, (memory, disk): (u64, u64), mounts: &Mounts) -> request::Container {
    let (fuse_file_mounts, fuse_directory_mounts) = mounts.lists().await;
    request::Container {
        image: template.image.clone(),
        template: template_id.to_string(),
        which: request::Which::Owner(owner),
        memory,
        disk,
        volume_mounts: Vec::new(),
        fuse_file_mounts,
        fuse_directory_mounts,
        arguments: template.arguments.clone(),
    }
}

/// The container a dependency tool that stands alone of any agent's
/// run is — an eager tool, or a lazy one shared by many agents: its
/// template's image and arguments, the `limits`, with the template's id
/// and the tool's `owner`,
/// and no mount of any kind — it is not one agent's, and names no
/// volume.
pub fn alone(template_id: &str, owner: key::Owner, template: &dependencies::Template, (memory, disk): (u64, u64)) -> request::Container {
    request::Container {
        image: template.image.clone(),
        template: template_id.to_string(),
        which: request::Which::Owner(owner),
        memory,
        disk,
        volume_mounts: Vec::new(),
        fuse_file_mounts: Vec::new(),
        fuse_directory_mounts: Vec::new(),
        arguments: template.arguments.clone(),
    }
}

/// A template's image as a run names it: the digest and every
/// reference, which the chooser judges a provider by before the
/// container is built — see
/// [`capable::registry`](super::capable::registry).
pub fn image(image: &TemplateImage) -> request::Image {
    request::Image {
        digest: image.digest.clone(),
        references: image
            .references
            .iter()
            .map(|reference| request::Reference {
                registry: reference.registry.clone(),
                name: reference.name.clone(),
            })
            .collect(),
    }
}
