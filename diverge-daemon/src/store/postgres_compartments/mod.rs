//! The compartment records: every compartment of the database a
//! container has named in a connection, on record from the first
//! connection that named it.
//!
//! [`Entry`] is one as the store holds it: its role, which names it,
//! the compartment whole, what kind of container it is of, its tags
//! and since when. [`all`] and [`by_role`] load; [`register`] puts one
//! on record, or leaves the one there is; [`set_tags`] writes the
//! tags; [`delete`] removes the record, the role and the schema being
//! the caller's to drop beside it. [`Holds`] is what keeps the
//! compartments a delete of their own removes from being deleted,
//! loaded once for many. [`template_exists`] and [`image_kind`] say
//! whether what a compartment would be of is there, for one made from
//! outside its container.
//!
//! Its own files are flattened into it, so everything is named
//! through this module and not through the file it lives in.

mod entry;
mod holds;
mod load;
mod of;
mod write;

pub use entry::*;
pub use holds::*;
pub use load::*;
pub use of::*;
pub use write::*;
