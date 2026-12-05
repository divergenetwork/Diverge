"""The database: the one Postgres the daemon serves into its containers.

Something inside a container dials Postgres, and the connection is
carried out to the daemon as the provider protocol's `postgres`
states, a pair of channels per connection, raw. The daemon is the end
that holds the database — the provider's `PostgresDialer` is its part
— and it answers each connection's handshake itself, performs its own
toward exactly one database as that container's role, and relays
everything after unread; the database is the same for every container,
and the daemon keeps its own records in it too. Which database is the
daemon's `Mode`, and the mode is the daemon's CONFIGURATION, read when
it starts: LOCAL, a Postgres the daemon runs itself, beside it; or
REMOTE, one the daemon dials at a URL its configuration gives. `get`
answers the mode; `list` lists the container connections open through
the database now; `compartments` are what those connections reach.
Nothing on this wire changes the mode: a daemon that is to serve
another database is configured and started again, and what the old
database holds stays there.

# What a container sees

Nothing of this. A container's driver dials its own proxy, as the one
user every container names, on the port of one of its three databases
(`POSTGRES_INSTANCE_PORT`, `POSTGRES_TEMPLATE_PORT`,
`POSTGRES_IMAGE_PORT`); which Postgres is behind
that is the daemon's to decide, and the mode changes nothing the
container is told.

# Three compartments per container

What a connection reaches is one compartment: one login role and one
schema of the same name, owned by the role, with the role's search
path pinned to that schema alone, made at the first connection that
names it. Which compartment is the database the driver chose by its
port — `instance`, the container's own; `template`, its template's;
`image`, its image's — and the daemon's alone to resolve: see `compartments`,
which also lists them, tags them and deletes them. An unqualified
table name lands in the compartment and resolves in it; another
compartment's table is `permission denied`, as Postgres says it; the
role is a member of nothing, so no `SET ROLE` reaches further, and no
one connection reaches two. The container holds no credential: its
driver is asked no password, and the daemon authenticates toward the
database for it, from the run scope the connection arrived on. A name
that is none of the three, and `instance` from a dependency tool whose
image's `scope` is `template`, are refused in Postgres's own words for
a database that does not exist.

# The URL is never answered whole

A remote mode's URL may carry a password, and the daemon keeps it; a
get answers the URL with the password taken out, as the providers'
credentials are never answered."""

from typing import TYPE_CHECKING

from diverge_sdk._lazy import submodules

from .connection import *  # noqa: F403
from .container import *  # noqa: F403
from .mode import *  # noqa: F403

if TYPE_CHECKING:
    from . import (
        compartments as compartments,
        get as get,
        list as list,
    )

if not TYPE_CHECKING:
    __getattr__, __dir__ = submodules(__name__, ("compartments", "get", "list",))
