//! Postgres: where the driver dials.
//!
//! The proxy is a database to the program beside it — three pgwire
//! listeners on the container's loopback, one per [`Scope`], each
//! carrying every connection to that scope's compartment, raw, one
//! connection one session. No method here speaks the protocol: the
//! program's driver does, as it would to any Postgres, and what it
//! needs from this crate is where — the address, or the whole URL.
//! The port names the scope, and nothing else is chosen: a
//! compartment is one database and the one role that owns it, and
//! every connection is the owner's. The proxy reads no byte of a
//! connection: it says which scope by the listener the socket
//! arrived on, in the channel request it opens — see
//! [`Connect`](crate::shared::containers::postgres::request::Connect).

use std::net::{Ipv4Addr, SocketAddr, SocketAddrV4};

use serde::{Deserialize, Serialize};

use crate::container_proxy::inside::Client;

/// The port of the proxy's pgwire listener for the container's
/// `instance` scope, inside the container: its own, beside
/// [`INSIDE_PORT`](crate::container_proxy::inside::INSIDE_PORT),
/// because pgwire is not HTTP and cannot share a listener with the
/// paths. The proxy binds it; the program's driver dials it; one copy
/// of the number.
pub const POSTGRES_INSTANCE_PORT: u16 = 81;

/// The port of the listener for the `template` scope.
pub const POSTGRES_TEMPLATE_PORT: u16 = 82;

/// The port of the listener for the `image` scope.
pub const POSTGRES_IMAGE_PORT: u16 = 83;

/// Which of its three compartments a container's connection reaches:
/// the listener the driver dials, see [`port`](Self::port). Snake case
/// in JSON: `"instance"`, `"template"`, `"image"`. The rules, which
/// are the caller's to keep:
///
/// 1. **`instance` is the container's own.** An agent's, or a
///    tool's that one agent owns.
///    Nothing else reaches it.
/// 2. **`template` is every container's made from the same
///    template.** An agent template's, or a tool template's across
///    every tool made from it.
/// 3. **`image` is every container's of the same image**, by digest.
/// 4. **A tool whose image's `scope` is `template` has no
///    `instance`.** It runs for no one agent, and a connection to the
///    `instance` port is refused, as a database that does not exist
///    is.
///
/// One connection reaches one of them; a program may hold any number
/// of connections to each.
#[derive(Debug, Clone, Copy, PartialEq, Eq, Hash, Serialize, Deserialize)]
#[derive(schemars::JsonSchema)]
#[schemars(rename = "PostgresScope")]
#[serde(rename_all = "snake_case")]
pub enum Scope {
    /// The container's own: rule 1.
    Instance,
    /// Its template's: rule 2.
    Template,
    /// Its image's: rule 3.
    Image,
}

impl Scope {
    /// Every scope, in the order of their bytes and their ports.
    pub const ALL: [Scope; 3] = [Scope::Instance, Scope::Template, Scope::Image];

    /// The scope's name: `instance`, `template` or `image`.
    pub const fn name(self) -> &'static str {
        match self {
            Scope::Instance => "instance",
            Scope::Template => "template",
            Scope::Image => "image",
        }
    }

    /// The port of the scope's listener on the container's
    /// loopback: `81`, `82` or `83`.
    pub const fn port(self) -> u16 {
        match self {
            Scope::Instance => POSTGRES_INSTANCE_PORT,
            Scope::Template => POSTGRES_TEMPLATE_PORT,
            Scope::Image => POSTGRES_IMAGE_PORT,
        }
    }

    /// The scope a name is, or `None` for a name that is none of
    /// the three.
    pub fn named(name: &str) -> Option<Scope> {
        match name {
            "instance" => Some(Scope::Instance),
            "template" => Some(Scope::Template),
            "image" => Some(Scope::Image),
            _ => None,
        }
    }
}

impl Client {
    /// Where to point the driver for one of the container's scopes:
    /// the proxy's pgwire listener for it on the container's loopback.
    ///
    /// Every connection the driver opens here is one session with that
    /// scope's compartment, see [`Scope`], opened as the driver asks and held
    /// until either side hangs up; a pool is the ordinary case. The
    /// proxy passes everything through unread, TLS negotiation
    /// included. A session that ended is a hang-up the driver already
    /// knows how to report, and the proxy retries nothing: a socket
    /// cannot be resumed, and a pool reconnects on its own.
    pub fn postgres_address(&self, scope: Scope) -> SocketAddr {
        SocketAddr::V4(SocketAddrV4::new(Ipv4Addr::LOCALHOST, scope.port()))
    }

    /// The whole URL of one of the container's scopes, for a driver
    /// that takes one: `postgres://admin@127.0.0.1:81?sslmode=disable`.
    ///
    /// The port is the [`Scope`]'s, which is what chooses it. The user
    /// chooses nothing and nothing reads it: it is there because some
    /// drivers fail where a URL names none. There is no password, as a
    /// container has no credential of its own to offer, and no path: a
    /// driver that wants a database name sends one that nothing reads
    /// either. TLS is off, because the proxy
    /// is loopback and the conduit beyond it is the provider's to
    /// secure; a driver that negotiated TLS here would be negotiating
    /// with whatever the caller routed the bytes to.
    pub fn postgres_url(&self, scope: Scope) -> String {
        format!("postgres://admin@127.0.0.1:{}?sslmode=disable", scope.port())
    }
}
