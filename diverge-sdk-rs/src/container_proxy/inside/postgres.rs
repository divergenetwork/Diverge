//! Postgres: where the driver dials.
//!
//! The proxy is a database to the program beside it — three pgwire
//! listeners on the container's loopback, one per database, each
//! carrying every connection to the caller's own database, raw, one
//! connection one session. No method here speaks the protocol: the
//! program's driver does, as it would to any Postgres, and what it
//! needs from this crate is where — the address, or the whole URL —
//! and as whom. The port names the database; the user names the role,
//! [`POSTGRES_USER`] for the compartment's owner or a name of the
//! program's own, see [`role_error`]. The proxy reads no byte of a
//! connection: it says which database by the listener the socket
//! arrived on, in the channel request it opens — see
//! [`Connect`](crate::shared::containers::postgres::request::Connect) —
//! and the caller reads the user from the driver's startup message.

use std::net::{Ipv4Addr, SocketAddr, SocketAddrV4};

use serde::{Deserialize, Serialize};

use crate::container_proxy::inside::Client;

/// The port of the proxy's pgwire listener for the container's
/// `instance` database, inside the container: its own, beside
/// [`INSIDE_PORT`](crate::container_proxy::inside::INSIDE_PORT),
/// because pgwire is not HTTP and cannot share a listener with the
/// paths. The proxy binds it; the program's driver dials it; one copy
/// of the number.
pub const POSTGRES_INSTANCE_PORT: u16 = 81;

/// The port of the listener for the `template` database.
pub const POSTGRES_TEMPLATE_PORT: u16 = 82;

/// The port of the listener for the `image` database.
pub const POSTGRES_IMAGE_PORT: u16 = 83;

/// The user that connects as the compartment's owner: the role that
/// owns the database, every schema and every object in it, and
/// decides with `GRANT`, `REVOKE` and row security what every other
/// role of the compartment may do. Not a credential: the caller's
/// side is the authority on what the connection may reach.
pub const POSTGRES_USER: &str = "admin";

/// The longest role name, in bytes: what Postgres's 63 leaves once the
/// compartment's own name and the `_` before the role's are taken.
pub const ROLE_MAX_LEN: usize = 29;

/// Why a user is no role of a compartment.
#[derive(Debug, Clone, Copy, PartialEq, Eq, Hash)]
pub enum RoleError {
    /// No name at all.
    Empty,
    /// More than [`ROLE_MAX_LEN`] bytes, carrying how many.
    Long(usize),
    /// A character other than `a`–`z`, `0`–`9` and `_`, carrying it.
    Character(char),
}

impl std::fmt::Display for RoleError {
    fn fmt(&self, f: &mut std::fmt::Formatter<'_>) -> std::fmt::Result {
        match self {
            RoleError::Empty => f.write_str("a role name is empty"),
            RoleError::Long(len) => write!(f, "a role name is {len} bytes, more than {ROLE_MAX_LEN}"),
            RoleError::Character(character) => write!(
                f,
                "a role name holds {character:?}, and holds only `a` to `z`, `0` to `9` and `_`"
            ),
        }
    }
}

impl std::error::Error for RoleError {}

/// Whether a user names a role of a compartment, and why not. The
/// rules, which the caller checks before it makes or dials anything:
///
/// 1. **One to [`ROLE_MAX_LEN`] bytes.**
/// 2. **Only `a`–`z`, `0`–`9` and `_`.** Lowercase, so that a name
///    written unquoted in the program's SQL — `GRANT … TO name` — is
///    the name, Postgres folding nothing.
/// 3. **[`POSTGRES_USER`] is the compartment's owner.** Any other is a
///    role of the compartment's own, made by its first connection with
///    nothing but the right to connect: what it may do is the owner's
///    to grant. Its name in Postgres is the compartment's database's,
///    `_`, and the name: `current_database() || '_' || 'name'`, as the
///    program's SQL computes it.
pub fn role_error(role: &str) -> Option<RoleError> {
    if role.is_empty() {
        return Some(RoleError::Empty);
    }
    if role.len() > ROLE_MAX_LEN {
        return Some(RoleError::Long(role.len()));
    }
    role.chars()
        .find(|character| !matches!(character, 'a'..='z' | '0'..='9' | '_'))
        .map(RoleError::Character)
}

/// Which of its databases a container's connection reaches: the
/// listener the driver dials, see [`port`](Self::port). Snake case in
/// JSON and in the URL: `"instance"`, `"template"`, `"image"`. The
/// rules, which are the caller's to keep:
///
/// 1. **`instance` is the container's own.** An agent's, a standalone
///    tool's, or a dependency tool's for the one agent it runs for.
///    Nothing else reaches it.
/// 2. **`template` is every container's made from the same
///    template.** An agent template's, a tool template's, or a
///    dependency template's across every agent that declares it.
/// 3. **`image` is every container's of the same image**, by digest.
/// 4. **A dependency tool whose image's `scope` is `template` has no
///    `instance`.** It runs for no one agent, and a connection to the
///    `instance` port is refused, as a database that does not exist
///    is.
///
/// One connection reaches one of them; a program may hold any number
/// of connections to each.
#[derive(Debug, Clone, Copy, PartialEq, Eq, Hash, Serialize, Deserialize)]
#[derive(schemars::JsonSchema)]
#[schemars(rename = "PostgresDatabase")]
#[serde(rename_all = "snake_case")]
pub enum Database {
    /// The container's own: rule 1.
    Instance,
    /// Its template's: rule 2.
    Template,
    /// Its image's: rule 3.
    Image,
}

impl Database {
    /// Every database, in the order of their bytes and their ports.
    pub const ALL: [Database; 3] = [Database::Instance, Database::Template, Database::Image];

    /// The database's name, the path of its URL: `instance`, `template`
    /// or `image`. A label for the program's driver and its logs; the
    /// port is what chooses.
    pub const fn name(self) -> &'static str {
        match self {
            Database::Instance => "instance",
            Database::Template => "template",
            Database::Image => "image",
        }
    }

    /// The port of the database's listener on the container's
    /// loopback: `81`, `82` or `83`.
    pub const fn port(self) -> u16 {
        match self {
            Database::Instance => POSTGRES_INSTANCE_PORT,
            Database::Template => POSTGRES_TEMPLATE_PORT,
            Database::Image => POSTGRES_IMAGE_PORT,
        }
    }

    /// The database a name is, or `None` for a name that is none of
    /// the three.
    pub fn named(name: &str) -> Option<Database> {
        match name {
            "instance" => Some(Database::Instance),
            "template" => Some(Database::Template),
            "image" => Some(Database::Image),
            _ => None,
        }
    }
}

impl Client {
    /// Where to point the driver for one of the container's databases:
    /// the proxy's pgwire listener for it on the container's loopback.
    ///
    /// Every connection the driver opens here is one session with that
    /// database, see [`Database`], opened as the driver asks and held
    /// until either side hangs up; a pool is the ordinary case. The
    /// proxy passes everything through unread, TLS negotiation
    /// included. A session that ended is a hang-up the driver already
    /// knows how to report, and the proxy retries nothing: a socket
    /// cannot be resumed, and a pool reconnects on its own.
    pub fn postgres_address(&self, database: Database) -> SocketAddr {
        SocketAddr::V4(SocketAddrV4::new(Ipv4Addr::LOCALHOST, database.port()))
    }

    /// The whole URL of one of the container's databases as its owner,
    /// for a driver that takes one:
    /// `postgres://admin@127.0.0.1:81?sslmode=disable`. See
    /// [`postgres_url_as`](Self::postgres_url_as).
    pub fn postgres_url(&self, database: Database) -> String {
        self.postgres_url_as(database, POSTGRES_USER)
    }

    /// The whole URL of one of the container's databases as a role:
    /// `postgres://reader@127.0.0.1:82?sslmode=disable`.
    ///
    /// The user is the role — [`POSTGRES_USER`] for the owner, or a
    /// name [`role_error`] passes — with no password: a container has
    /// no credential of its own to offer. The port is the
    /// [`Database`]'s, which is what chooses it, and there is no path:
    /// the port names the database, and a driver that wants a database
    /// name sends one that nothing reads. TLS is off, because the proxy
    /// is loopback and the conduit beyond it is the provider's to
    /// secure; a driver that negotiated TLS here would be negotiating
    /// with whatever the caller routed the bytes to.
    pub fn postgres_url_as(&self, database: Database, role: &str) -> String {
        format!("postgres://{role}@127.0.0.1:{}?sslmode=disable", database.port())
    }
}
