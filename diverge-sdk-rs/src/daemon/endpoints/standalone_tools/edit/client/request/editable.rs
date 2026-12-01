//! The tool as a patch sees it.

use serde::{Deserialize, Serialize};

use crate::daemon::agent_log::Identity;
use crate::daemon::expose::Expose;
use crate::daemon::endpoints::agents::create::client::request::{FuseMount, VolumeMount};

/// The members of a tool an edit may change, as one JSON document:
/// what a patch is applied to, and what its result must be again —
/// every member present, a member the patch takes away read as
/// absent or empty, and no member this type does not have.
///
/// # The tool's own, and nothing of its template
///
/// Every member here is what the tool's create named beside its
/// template, as [`Inner`](crate::daemon::create::Inner) states it.
/// The template's provider and the template's mounts are not in this
/// document, and no patch reaches them: an edit adds to what the
/// template says, and takes away only what the tool added.
///
/// # What is not here
///
/// The template, the index, who made the tool and when: none of them
/// changes after the create.
#[derive(Debug, Clone, PartialEq, Default, Serialize, Deserialize)]
#[derive(schemars::JsonSchema)]
#[serde(deny_unknown_fields)]
pub struct Editable {
    /// The name, unique across the daemon's standalone and connected
    /// tools together; another's is the edit's `InUse`. `null`, the
    /// tool has no name, and is reached
    /// once and for all only.
    #[serde(default)]
    pub name: Option<String>,
    /// The tool's own provider, where its template names none.
    /// `null`, it has none, and the daemon chooses a provider at each
    /// start. A result that names one, the template naming one, is
    /// the edit's error. A result whose provider differs, the tool's
    /// container running, is answered `Active`.
    #[serde(default)]
    pub provider: Option<Identity>,
    /// Volumes of the provider in effect — the template's, or this
    /// document's — as the tool is to mount them after its
    /// template's own: see [`VolumeMount`]. Ordered, and applied in
    /// order; no mount's path, in any list, is a prefix of another's.
    /// With no provider in effect, an entry is the edit's error; so
    /// is one naming a volume the provider in effect does not list.
    #[serde(default)]
    pub volume_mounts: Vec<VolumeMount>,
    /// Files of providers' volumes served live across the daemon,
    /// mounted one each over FUSE after the template's own: see
    /// [`FuseMount`].
    #[serde(default)]
    pub fuse_file_mounts: Vec<FuseMount>,
    /// Directories of providers' volumes served live across the
    /// daemon, mounted one each over FUSE after the template's own:
    /// see [`FuseMount`].
    #[serde(default)]
    pub fuse_directory_mounts: Vec<FuseMount>,
    /// What of the tool is reached at a public URL beside what its
    /// template exposes: see [`expose`](crate::daemon::expose). A
    /// result that differs is taken whether the tool's container is
    /// running or not: an exposure is the record's, not the run's.
    #[serde(default)]
    pub expose: Vec<Expose>,
}
