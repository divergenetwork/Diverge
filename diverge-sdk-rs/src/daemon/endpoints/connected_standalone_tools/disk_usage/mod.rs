//! Asking how much of its own disk a connected standalone tool's container is using.
//!
//! One request, one answer. A client names a connected standalone tool; the daemon asks
//! the provider of the container it is deployed in and answers with
//! the count in bytes, or with why there is none, and the scope
//! finishes. Nothing is started for it: a connected standalone tool with no container
//! running is answered `NotDeployed`. See
//! [`usage`](crate::daemon::usage) for the rules, which are the same
//! for every request that asks one.
//!
//! The container is another daemon's. The daemon asks the daemon that
//! owns the tool, as a
//! [standalone tool](crate::daemon::endpoints::standalone_tools::disk_usage)
//! of that daemon's own, and passes back what it answers:
//! `NotDeployed` is that daemon's container not running, and
//! `Forbidden` may be that daemon's refusal of this one's account.
//!
//! Split by who SENDS, as everywhere else. A client asks — so the
//! question is in [`client`] — and the daemon answers, so the answer
//! is in [`server`].

pub mod client;
pub mod server;
