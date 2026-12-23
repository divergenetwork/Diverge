//! What a template names, and what a create names beside its
//! template, checked: the providers, the volumes mounted. Shared by
//! the agents and tools creates and edits and their templates'
//! creates, which name the same things. A template's own are checked
//! at its create; a record's own at its create and at its edits,
//! [`pin`] saying first what the template leaves the record to name.
//!
//! Each check answers in the create's own vocabulary — [`Checked`],
//! and [`Mounted`] for the mounts, whose one answer more is a
//! provider's capabilities excluding a mount — so a handler maps the
//! answer to its frame and nothing else. For an edit of a record
//! whose container runs, [`additions`] is what the patch may do to
//! its mounts — add — and [`runtime_mount`] makes one such addition
//! into the running container, the provider waited for.
//!
//! Its own files are flattened into it, so everything is named
//! through this module and not through the file it lives in.

mod additions;
mod checked;
mod mounted;
mod mounts;
mod own;
mod patched;
mod provider;
mod runtime_mount;

pub use additions::*;
pub use checked::*;
pub use mounted::*;
pub use mounts::*;
pub use own::*;
pub use patched::*;
pub use provider::*;
pub use runtime_mount::*;
