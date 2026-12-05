//! The database, served into every container: three compartments per
//! container, on any Postgres.
//!
//! The daemon keeps its records in one Postgres and serves that same
//! Postgres to its containers — its own, started beside it, or a
//! remote one at a URL — and asks of it as little as possible: two
//! privileges on the role the URL names, `CREATEROLE` and `CREATE` on
//! the database, and nothing on the server. No superuser, no
//! extension, no change to its configuration.
//!
//! A COMPARTMENT is one login role and one schema of the same name,
//! owned by the role, in the one database: `diverge_`, then forty hex
//! of the hash of what the compartment is — see [`role_of`]. A
//! container reaches three, and its connection names which by the
//! proxy's listener its driver dials, which the provider's channel
//! request carries: `instance`, the container's own;
//! `template`, every container's made from its template; `image`,
//! every container's of its image. Which those are for each kind of
//! container is [`Reached`]'s to state; a dependency tool whose
//! image's scope is `template` has no `instance`. A compartment is
//! made by the first connection that names it — a container's, or a
//! client's own, opened from outside the container by a request of
//! [`postgres_compartments`](crate::serve::postgres::compartments) —
//! or early, by that family's create, and by nothing else:
//! until then it is on no record and has no role, and a container
//! that never names one of its three leaves that one unmade. Whoever
//! asks, there is one making, [`provisioned`], and one connection,
//! [`connect`], held by a [`Holder`]. The
//! making is its record and its role together, in one
//! transaction under an advisory lock, by statements every Postgres
//! since 10 takes — the role with a SCRAM-SHA-256 verifier, a member
//! of nothing, able to create nowhere but its schema, its search path
//! pinned to that schema alone. It is removed, by [`remove`], with
//! what it is of — an agent's or a tool's own at the agent's or the
//! tool's delete, a template's at the template's — or, for a
//! dependency template's and for an image's, by a delete of its own,
//! see [`postgres_compartments`](crate::serve::postgres::compartments).
//! The role's password is the daemon's, minted in memory for the
//! daemon's life and never written anywhere, one per role whichever
//! container reaches it; nothing is ever handed to the container.
//!
//! A CONNECTION a container opens arrives on its run scope as a pair
//! of channels, raw pgwire, the first naming the database. The daemon
//! answers the container's handshake itself — an `SSLRequest` is
//! answered `N`, the startup message read for its parameters alone,
//! `AuthenticationOk` sent, since the loopback is the trust boundary —
//! and performs its own toward the database as the compartment's
//! role: the URL dialled, TLS by its `sslmode` as libpq reads it, a
//! startup message of the daemon's with the container's parameters
//! passed through, and whatever the server asks answered —
//! SCRAM-SHA-256, md5, or cleartext over TLS alone — through the
//! `postgres-protocol` crate. What the database said at its
//! handshake, every `ParameterStatus`, the `BackendKeyData` and
//! `ReadyForQuery`, is forwarded to the container as it was; after
//! that every message either way is relayed whole and unread. A
//! `CancelRequest` is sent on for a backend key the same container's
//! session was given, and dropped for any other. Either end ending
//! ends the other.
//!
//! [`Target`] is what the daemon knows of its database; [`reached`]
//! and [`role_of`] name a container's compartments;
//! [`provision`] is the statements; [`Scope`] is a role's password in
//! memory and the role made once per daemon life; [`connect`] is one
//! connection, handshake to end. Not guaranteed, as the design says: names leak through the
//! catalog, `public` is the database's, `LISTEN` and advisory locks
//! are database-wide, and resources are shared.
//!
//! Its own files are flattened into it, so everything is named
//! through this module and not through the file it lives in.

mod holder;
mod scope;
mod scopes;
mod target;

pub mod connect;
pub mod provision;

pub use holder::*;
pub use scope::*;
pub use scopes::*;
pub use target::*;
