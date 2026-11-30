//! Create request data.
//!
//! What a caller hands the daemon to create an agent under a name, in
//! one [`Inner`](crate::daemon::create::Inner) shared with the tools
//! create and flattened into the [`Frame`]:
//! the [`Frame`] names the
//! [`template`](crate::daemon::endpoints::agents::templates) the
//! agent is made from, and carries what is the agent's own beside
//! it: a provider where the template names none, [`VolumeMount`]s on
//! the provider in effect, [`FuseMount`]s from whichever providers
//! hold them, and the name. [`Provider`] is the pin a template
//! carries: a provider and its volume mounts together. [`Image`] is the shape a template and a tool
//! name their image by — a digest, and the [`Reference`]s under which
//! its bytes may be fetched — defined here beside the mounts. The daemon's own
//! definitions, not the provider's container request: what a daemon
//! asks a provider for on an agent's behalf is the daemon's to
//! compose, and the two will part.

mod frame;
mod fuse_mount;
mod image;
mod provider;
mod reference;
mod volume_mount;

pub use frame::*;
pub use fuse_mount::*;
pub use image::*;
pub use provider::*;
pub use reference::*;
pub use volume_mount::*;
