//! The remote daemons this daemon reaches: one record per account of
//! ours on one of them.
//!
//! A record names the remote by the identity it answers a handshake as,
//! our account there by the identity of the host's this daemon presents,
//! and is keyed by the
//! [`DaemonId`](diverge_sdk::daemon::endpoints::daemons::DaemonId) those
//! two hash to — kept as a `BIGINT`, see [`to_column`]; it carries the
//! address the remote is dialled at, a
//! description, tags, when it was added and by whom, and only the
//! address, the description and the tags ever change. Several records may name the
//! same remote. A record a remote tool names is not deleted — see
//! [`in_use::daemon`](crate::store::in_use::daemon).
//!
//! Its own files are flattened into it, so everything is named
//! through this module and not through the file it lives in.

mod daemons;

pub use daemons::*;
