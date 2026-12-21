//! Providers: the records of the providers the daemon works with.
//!
//! A provider is where containers run and volumes live. Which providers
//! the daemon works with is its records', kept in its database: one per
//! provider [`Identity`](crate::shared::Identity), each with the
//! [`Direction`] its connection is made in — the provider dials the
//! daemon, from the IPs it may, or the daemon dials it — and whether
//! it is enabled. The rules:
//!
//! 1. **By identity.** Whichever end dialled, the mutual handshake
//!    establishes the provider's identity, and the daemon works with a
//!    provider only when that identity has an enabled record whose
//!    direction is the one the connection was made in.
//! 2. **Any number of connections.** The daemon keeps a pool of
//!    connections to each provider, between the `min` and the `max`
//!    of its `connections` settings, and puts each thing it asks on
//!    one drawn at random, the likelier the more room it has. To a
//!    provider it dials it opens
//!    them itself, ahead of need, and closes those left unused; a
//!    provider that dials the daemon opens as many as it will, and
//!    the daemon uses every one. All of them are the one provider,
//!    which is connected while there is at least one.
//! 3. **Changes take effect at once.** [`add`] dials an outgoing
//!    provider; [`edit`] closes a connection only when the
//!    record's `ips` no longer admit its source address, and takes
//!    down the runs on that connection alone; [`enable`]
//!    dials or admits it again; [`disable`] stops the dials, refuses a
//!    dial in, closes every connection, and takes down every run on
//!    the provider, each run's log keeping the reason.
//! 4. **A delete stops nothing.** [`delete`] forgets only a disabled
//!    provider that no agent, tool or template is pinned to or mounts the volumes
//!    of; its volumes' tags go with it.
//! 5. **A provider carries nothing between daemons.** A provider runs
//!    this daemon's containers, keeps its volumes and its images, and
//!    exposes its tools. Another daemon is not reached through one:
//!    see [`daemons`](crate::daemon::endpoints::daemons).
//!
//! [`get`] answers one provider by its identity, and [`list`] lists
//! them, each with where the daemon stands with it; [`tag`] and
//! [`untag`] change their tags.
//!
//! # Where the daemon stands with each
//!
//! A list or a get reports the daemon's [`Status`] with the provider:
//! no connection; one the daemon uses, with the version and the
//! capabilities the provider answered its `info` ask, cached for the
//! connection's life; or one the daemon holds open and never uses,
//! the provider's version not being the daemon's. The daemon asks a
//! provider nothing its capabilities exclude, and counts it connected
//! only once the answer is cached. Beside the status, an item carries
//! the provider's latest `capacity` answer, which the daemon polls for
//! and caches; a list kept open hears each new answer as the item
//! changed.

mod direction;
mod ip;
mod status;

pub use direction::*;
pub use ip::*;
pub use status::*;

pub mod add;
pub mod delete;
pub mod disable;
pub mod edit;
pub mod enable;
pub mod get;
pub mod list;
pub mod tag;
pub mod untag;
