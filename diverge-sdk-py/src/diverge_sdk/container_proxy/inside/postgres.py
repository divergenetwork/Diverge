"""Postgres: where the driver dials.

The proxy is a database to the program beside it - three pgwire
listeners on the container's loopback, one per `Scope`, each
carrying every connection to that scope's compartment, raw, one
connection one session. No method here speaks the protocol: the
program's driver does, as it would to any Postgres, and what it
needs from this crate is where - the address, or the whole URL.
The port names the scope, and nothing else is chosen: a
compartment is one database and the one role that owns it, and
every connection is the owner's. The proxy reads no byte of a
connection: it says which scope by the listener the socket
arrived on, in the channel request it opens - see
`Connect`."""

from __future__ import annotations

from typing import Literal, get_args

__all__ = [
    "POSTGRES_INSTANCE_PORT",
    "POSTGRES_TEMPLATE_PORT",
    "POSTGRES_IMAGE_PORT",
    "Scope",
    "scope_name",
    "scope_named",
    "scope_port",
    "postgres_address",
    "postgres_url",
]

POSTGRES_INSTANCE_PORT = 81
"""The port of the proxy's pgwire listener for the `instance` scope,
inside the container. Each scope has a listener of its own, beside
`INSIDE_PORT`, because pgwire is not HTTP and cannot share a listener
with the paths, and because the proxy reads no byte of a connection: the
port a driver dials is the only thing that can say which scope it
means. The proxy binds it; the program's driver dials it; one copy of
the number."""

POSTGRES_TEMPLATE_PORT = 82
"""The port of the proxy's pgwire listener for the `template` scope.
See `POSTGRES_INSTANCE_PORT`."""

POSTGRES_IMAGE_PORT = 83
"""The port of the proxy's pgwire listener for the `image` scope. See
`POSTGRES_INSTANCE_PORT`."""

Scope = Literal["instance", "template", "image"]
"""Which of its three compartments a container's connection reaches: the
listener the driver dials (`scope_port`). Snake case in JSON:
`"instance"`, `"template"`, `"image"`. The rules, which are the caller's
to keep:

1. **`instance` is the container's own.** An agent's, or a tool's that
   one agent owns. Nothing else reaches it.
2. **`template` is every container's made from the same template.** An
   agent template's, or a tool template's across every tool made from
   it.
3. **`image` is every container's of the same image**, by digest.
4. **A tool whose image's `scope` is `template` has no
   `instance`.** It runs for no one agent, and a connection that names
   `instance` is refused, as a database that does not exist is.
5. **No other name is a scope.** A connection that names anything else
   is refused the same way.

One connection reaches one of them; a program may hold any number of
connections to each."""


def scope_name(scope: Scope) -> str:
    """The scope's name: `instance`, `template` or `image`. The Rust's
    `Scope::name`."""
    return scope


def scope_port(scope: Scope) -> int:
    """The port of the scope's listener on the container's loopback:
    `POSTGRES_INSTANCE_PORT`, `POSTGRES_TEMPLATE_PORT` or
    `POSTGRES_IMAGE_PORT`. The Rust's `Scope::port`."""
    if scope == "instance":
        return POSTGRES_INSTANCE_PORT
    if scope == "template":
        return POSTGRES_TEMPLATE_PORT
    return POSTGRES_IMAGE_PORT


def scope_named(name: str) -> Scope | None:
    """The scope a name is, or `None` for a name that is none of the
    three: rule 5. The Rust's `Scope::named`."""
    for scope in get_args(Scope):
        if scope == name:
            return scope
    return None


def postgres_address(scope: Scope) -> tuple[str, int]:
    """Where to point the driver for one of the container's scopes: the
    proxy's pgwire listener for it on the container's loopback,
    `("127.0.0.1", scope_port(scope))`, the host and port every socket
    API takes.

    Every connection the driver opens here is one session with that
    scope's compartment (the port is what chooses it, see `Scope`; the
    proxy reads no byte of the connection) opened as the driver asks and
    held until either side hangs up; a pool is the ordinary case. The
    proxy passes everything through unread, TLS negotiation included. A
    session that ended is a hang-up the driver already knows how to
    report, and the proxy retries nothing: a socket cannot be resumed,
    and a pool reconnects on its own."""
    return ("127.0.0.1", scope_port(scope))


def postgres_url(scope: Scope) -> str:
    """The whole URL of one of the container's scopes, for a driver that
    takes one: `postgres://admin@127.0.0.1:81?sslmode=disable`.

    The port is the `Scope`'s (`scope_port`), which is what chooses it.
    The user chooses nothing and nothing reads it: it is there because
    some drivers fail where a URL names none. There is no password, as a
    container has no credential of its own to offer, and no path: a
    driver that wants a database name sends one that nothing reads either.
    TLS is off, because the proxy is loopback and the conduit beyond it is
    the provider's to secure; a driver that negotiated TLS here would be
    negotiating with whatever the caller routed the bytes to."""
    return f"postgres://admin@127.0.0.1:{scope_port(scope)}?sslmode=disable"
