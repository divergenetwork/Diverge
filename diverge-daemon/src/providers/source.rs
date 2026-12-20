//! How a provider's connection was made.

use std::net::IpAddr;

/// How a provider's connection was made, and the IP at its other end:
/// kept in [`Live`](crate::daemon::Live) from the attach to the
/// connection's end, whatever the provider's standing. What an edit of
/// an incoming record's `ips` judges the live connection by.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum Source {
    /// The provider dialled the daemon, from this IP: the one its
    /// record's `ips` admitted at the handshake.
    Accepted(IpAddr),
    /// The daemon dialled the provider, and reached it at this IP. No
    /// record's `ips` speak of it.
    Dialled(IpAddr),
}
