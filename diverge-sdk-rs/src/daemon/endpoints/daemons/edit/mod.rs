//! Changing a remote daemon's record: its description and its address,
//! and nothing else. What it reaches and as whom — the remote, and our
//! account there — is its [`DaemonId`](super::DaemonId) and never
//! changes; reaching another daemon is a delete and an add. A
//! connection open to it is left as it is, and the next is dialled at
//! the address it has then.
//!
//! Split by who SENDS, as everywhere else. A client asks — so the
//! question is in [`client`] — and the daemon answers, so the answer is
//! in [`server`]. Neither side holds both halves of the exchange.

pub mod client;
pub mod server;
