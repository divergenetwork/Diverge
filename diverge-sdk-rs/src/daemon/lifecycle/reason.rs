//! Why a run ended unexpectedly.

use serde::{Deserialize, Serialize};

/// Why a run ended without anyone asking it to, as its
/// [`Undeployed`](super::Undeployed) says. Exactly one per unexpected
/// end; an expected end carries none.
#[derive(Debug, Clone, Copy, PartialEq, Eq, Hash, Serialize, Deserialize)]
#[derive(schemars::JsonSchema)]
#[serde(rename_all = "snake_case")]
pub enum Reason {
    /// The connection the run was on ended: one of those the daemon
    /// keeps to the run's provider, whether or not it has others to
    /// that provider still.
    ProviderLost,
    /// The provider was disabled, and every connection to it closed.
    ProviderDisabled,
    /// The provider's record was edited so that it no longer admits
    /// the connection the run was on, and that connection closed.
    ProviderEdited,
    /// The daemon stopped.
    DaemonStopped,
    /// The daemon ended without stopping — killed, or its host gone
    /// down — so the run's end was never kept; the daemon kept it at
    /// its next start, before anything else. Its `undeployed` is
    /// stamped then, not when the run in fact ended.
    DaemonDied,
    /// The provider ended the run with no word from the daemon: the
    /// container exited on its own.
    Exited,
    /// The run's stream failed; the `error` item kept before this one
    /// says how.
    Failed,
    /// A FUSE mount of the run's lost its serve: the connection the
    /// serve was on ended — to the provider that holds the mounted
    /// volume, or to the daemon the volume is on, at any hop. The
    /// container could no longer read or write what it mounted, so
    /// the run was ended.
    MountLost,
    /// Another daemon's tool only: the daemon that runs it ended the
    /// connect it was reached by — the tool detached there from the
    /// agent the connect was for, that agent deleted there or its
    /// lease run out, or a daemon relaying the connect lost the way —
    /// while the connection under it stayed.
    ConnectEnded,
}
