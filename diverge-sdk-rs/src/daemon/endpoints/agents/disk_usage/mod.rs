//! Asking how much of its own disk an agent's container is using.
//!
//! One request, one answer. A client names an agent; the daemon asks
//! the provider of the container it is deployed in and answers with
//! the count in bytes, or with why there is none, and the scope
//! finishes. Nothing is started for it: an agent with no container
//! running is answered `NotDeployed`. See
//! [`usage`](crate::daemon::usage) for the rules, which are the same
//! for every request that asks one.
//!
//! Split by who SENDS, as everywhere else. A client asks — so the
//! question is in [`client`] — and the daemon answers, so the answer
//! is in [`server`].

pub mod client;
pub mod server;
