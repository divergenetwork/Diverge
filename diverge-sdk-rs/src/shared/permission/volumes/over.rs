//! What is done to volumes that exist.

use serde::{Deserialize, Serialize};

/// The actions over volumes that exist, which a grant reaches as far as
/// its `within` says. Snake case on the wire: `"get"`, `"list"`,
/// `"delete"`, `"edit"`, `"stat"`, `"download"`, `"upload"`,
/// `"transfer"`, `"filetree"`, `"mount"`, `"fuse_serve"`.
#[derive(Debug, Clone, Copy, PartialEq, Eq, Hash, Serialize, Deserialize)]
#[derive(schemars::JsonSchema)]
#[serde(rename_all = "snake_case")]
pub enum Over {
    /// Get one, as
    /// [`volumes::get`](crate::civilization::endpoints::volumes::get) does.
    Get,
    /// List them, as
    /// [`volumes::list`](crate::civilization::endpoints::volumes::list) does;
    /// the list sends what the grant reaches.
    List,
    /// Delete one, as
    /// [`volumes::delete`](crate::civilization::endpoints::volumes::delete)
    /// does.
    Delete,
    /// Change one's size or mode, as
    /// [`volumes::edit`](crate::civilization::endpoints::volumes::edit) does.
    Edit,
    /// Walk one, as
    /// [`volumes::stat`](crate::civilization::endpoints::volumes::stat) does.
    Stat,
    /// Send the client files out of one, as
    /// [`volumes::download`](crate::civilization::endpoints::volumes::download)
    /// does.
    Download,
    /// Put files into one, as
    /// [`volumes::upload`](crate::civilization::endpoints::volumes::upload)
    /// does, and as a transfer landing in one does.
    Upload,
    /// Copy files out of one, as
    /// [`volumes::transfer`](crate::civilization::endpoints::volumes::transfer)
    /// does; where they land is judged by its own grant.
    Transfer,
    /// Name one in a container's mounts — a volume mount of the
    /// provider it is pinned to, or a FUSE mount of a file or a
    /// directory in it — at the container's
    /// [create](crate::civilization::endpoints::agents::create) or
    /// [edit](crate::civilization::endpoints::agents::edit), beside the grant
    /// over the container.
    Mount,
    /// See one's tree, as
    /// [`volumes::filetree`](crate::civilization::endpoints::volumes::filetree)
    /// does.
    Filetree,
    /// Have one served over FUSE to the caller, as
    /// [`volumes::fuse_serve`](crate::civilization::endpoints::volumes::fuse_serve)
    /// does: what another civilization's account holds here so that its own
    /// containers may mount from the volume. Its own action, implied
    /// by no other: `mount` names a volume in a container of THIS
    /// civilization's, and does not serve it to anyone.
    FuseServe,
}
