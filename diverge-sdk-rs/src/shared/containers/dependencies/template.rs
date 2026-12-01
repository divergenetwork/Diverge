//! One dependency, as an agent's program declares it.

use serde::{Deserialize, Serialize};
use serde_json::Value;

use super::Mount;
use super::super::request::Image;
use crate::daemon::endpoints::agents::create::client::request::{FuseMount, Provider};
use crate::daemon::expose::Expose;

/// One tool container an agent's program depends on: everything the
/// caller needs to deploy it that the tool's image does not say for
/// itself, as fields and not as words. A tool container depends on
/// nothing.
///
/// A [`Container`](crate::shared::containers::request::Container) is an
/// image, two limits, mounts and arguments. The image and the
/// arguments are here, member for member. The limits are the image's
/// own — the `memory` and the `disk` of its
/// [document](crate::shared::containers::info::Document) — and what
/// this adds to each. The mounts are of two kinds, and a declaration
/// may name both:
///
/// 1. **The caller's volumes.** A [`provider`](Self::provider) the
///    tool runs on with the volumes of it the tool mounts, and files
///    and directories of providers' volumes served live over FUSE —
///    [`fuse_file_mounts`](Self::fuse_file_mounts) and
///    [`fuse_directory_mounts`](Self::fuse_directory_mounts) — each
///    named as a daemon's own tool template names it.
/// 2. **The agent's own files and directories.**
///    [`agent_fuse_file_mounts`](Self::agent_fuse_file_mounts) and
///    [`agent_fuse_directory_mounts`](Self::agent_fuse_directory_mounts),
///    each a path in the agent container served live at a path in the
///    tool container: the caller serves the agent container, a
///    `containers::fuse_serve` of the path, and mounts the tool, a
///    `fuse::mount` answered from it.
///
/// # What the image says, and this does not
///
/// The image is a tool's: its document's `type` is `tool`, and a
/// declaration of an agent's image is the registration's error. The
/// same image may be made into a standalone tool as well, from a tool
/// template; that is no bar to declaring it here. That document, and
/// not this, says:
///
/// 1. How the tool is kept running, its
///    [`mode`](crate::shared::containers::info::Mode): lazy or eager.
/// 2. How far it is shared, its
///    [`scope`](crate::shared::containers::info::Scope): one per
///    agent, or one for all.
/// 3. The memory and the disk it needs.
///
/// So two agents that declare one image declare one kind of tool, and
/// no declaration says of an image what the image does not.
///
/// # The agent's mounts are a lazy tool's of one agent
///
/// An agent mount is the declaring agent's own path, so there must be
/// one agent whose path it is, and that agent's run must be the
/// tool's: only an image whose `mode` is `lazy` and whose `scope` is
/// `instance` is declared with any. A declaration that names an agent
/// mount of an image of any other mode or scope is the registration's
/// error.
///
/// # The volumes are any tool's
///
/// A provider and a volume mount are declared of an image of any
/// mode and any scope. The rules, each the registration's error where
/// it is not kept:
///
/// 1. **A provider only with volume mounts.** A
///    [`provider`](Self::provider) with no volume mount is refused. A
///    tool that names a provider runs on it and on no other; a tool
///    that names none runs where the caller chooses.
/// 2. **What is named exists.** The provider, and the provider of
///    every FUSE mount, is one the caller knows; every volume named is
///    one its provider lists when the agent registers; every volume is
///    served as the mount asks; and a mount of a volume on another
///    daemon names a record the caller has.
/// 3. **No permission is asked.** Naming a volume here takes no
///    `mount` over it, and naming another daemon's takes no `relay`
///    over its record: a declaration is the image's, and is deployed
///    as declared.
/// 4. **Held while declared.** A volume, a provider and another
///    daemon's record that the template names are in use for as long
///    as some agent's latest registration declares the template, and
///    none is deleted until no agent's does: an agent that registers
///    again without it, or is deleted, declares it no longer.
///
/// What the tool may ask of the caller is not here: the tool's own
/// program declares it at its registration, every time it starts, as a
/// standalone tool's does — see the `permissions` of the
/// [`register`](crate::container_proxy::inside::register) answer.
///
/// There are no instructions: everything the caller deploys is a
/// field, and the caller needs no prose to choose it. The daemon's
/// own tool templates are another thing: a record the daemon keeps,
/// named by a hash, made by a request, of a tool's image, run as a standalone tool;
/// this is what an agent's program declares and a caller deploys.
///
/// There is no name. A dependency is named by its ID: the lowercase
/// hexadecimal SHA-256 of its [`canonical`](crate::shared::canonical)
/// bytes — this template as compact JSON, absent members omitted, the
/// image's `references` absent too, every object key sorted at every
/// depth, the `arguments` and the mounts included — sixty-four characters, which the caller computes over
/// [`hashed`](Self::hashed). Two declarations with one id are one
/// dependency, and a list that declares one twice is refused; the same
/// template deployed for the same agent, on whatever provider, is the
/// same dependency, and the same template declared under the same
/// scope key, by whatever agent, is the same tool. The caller labels
/// the tool's MCP tools by the id when it merges lists, and the
/// program knows which tool serves each by the keys under `_meta`, see
/// [`shared::mcp`](crate::shared::mcp).
#[derive(Debug, Clone, PartialEq, Serialize, Deserialize)]
#[derive(schemars::JsonSchema)]
pub struct Template {
    /// The image: a digest and its references, as a
    /// `containers::tools::run` request names one. A dependency tool's.
    pub image: Image,
    /// The memory the tool container has beyond what its image says it
    /// needs, in bytes. `0` gives it what the image needs and no more.
    /// The container's limit is the image's own `memory` and this,
    /// summed: a sum past 2 to the power 64 less 1 is the
    /// registration's error.
    pub extra_memory: u64,
    /// The bytes the tool container may write beyond what its image
    /// says it needs. `0` gives it what the image needs and no more.
    /// The container's limit is the image's own `disk` and this,
    /// summed, as [`extra_memory`](Self::extra_memory) is.
    pub extra_disk: u64,
    /// The arguments the tool container is registered with — the
    /// `arguments` of the run request that makes it, verbatim.
    pub arguments: Value,
    /// The one provider the tool container runs on, and the volumes of
    /// that provider it mounts: see [`Provider`]. Named only with at
    /// least one volume mount. Absent, the caller chooses a provider
    /// at each start, and the tool mounts no volume of one directly.
    /// Absent from the JSON when absent here.
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub provider: Option<Provider>,
    /// Files of providers' volumes served live across the caller,
    /// mounted one each over FUSE into the tool container: see
    /// [`FuseMount`]. Of an image of any mode and scope. Absent when
    /// empty.
    #[serde(default, skip_serializing_if = "Vec::is_empty")]
    pub fuse_file_mounts: Vec<FuseMount>,
    /// Directories of providers' volumes served live across the
    /// caller, mounted one each over FUSE into the tool container: see
    /// [`FuseMount`]. Of an image of any mode and scope. Absent when
    /// empty.
    #[serde(default, skip_serializing_if = "Vec::is_empty")]
    pub fuse_directory_mounts: Vec<FuseMount>,
    /// Files of the agent container served live into the tool
    /// container, one each over FUSE: see [`Mount`]. The agent's path
    /// names a file; the tool's path is where it appears. Only of an
    /// image whose `mode` is `lazy` and whose `scope` is `instance`.
    /// Absent when empty.
    #[serde(default, skip_serializing_if = "Vec::is_empty")]
    pub agent_fuse_file_mounts: Vec<Mount>,
    /// Directories of the agent container served live into the tool
    /// container, one each over FUSE: see [`Mount`]. The agent's path
    /// names a directory, whose whole tree the tool sees; the tool's
    /// path is where it appears. Only of an image whose `mode` is
    /// `lazy` and whose `scope` is `instance`. Absent when empty.
    #[serde(default, skip_serializing_if = "Vec::is_empty")]
    pub agent_fuse_directory_mounts: Vec<Mount>,
    /// What of the tool is reached at a public URL: see
    /// [`expose`](crate::daemon::expose). Of an image of any mode and
    /// scope. Open for as long as some agent's latest registration
    /// declares the template. Absent when empty.
    #[serde(default, skip_serializing_if = "Vec::is_empty")]
    pub expose: Vec<Expose>,
}

impl Template {
    /// The template as its id hashes it: the same, with the image's
    /// references absent, since where the bytes may be fetched is not
    /// what the tool is.
    pub fn hashed(&self) -> Template {
        Template {
            image: self.image.hashed(),
            ..self.clone()
        }
    }

    /// Whether the template names any mount of the agent's files or
    /// directories: what only a lazy tool of one agent may.
    pub fn agent_mounts(&self) -> bool {
        !(self.agent_fuse_file_mounts.is_empty() && self.agent_fuse_directory_mounts.is_empty())
    }
}
