//! Create request data.
//!
//! What a caller hands the daemon to create a tool under a name, in
//! one [`Inner`](crate::daemon::create::Inner) shared with the agents
//! create and flattened into the [`Frame`]:
//! the [`Frame`] names the
//! [`template`](crate::daemon::endpoints::standalone_tools::templates) the tool
//! is made from and carries what is the tool's own beside it: a
//! provider where the template names none, [`VolumeMount`]s on the
//! provider in effect, [`FuseMount`]s from whichever providers hold
//! them, and the name. [`Provider`] is the pin a template carries. The types are the agents create's, named here
//! as well: a tool container is made of what an agent container is
//! made of.

mod frame;

pub use frame::*;
pub use crate::daemon::endpoints::agents::create::client::request::{FuseMount, Provider, VolumeMount};
