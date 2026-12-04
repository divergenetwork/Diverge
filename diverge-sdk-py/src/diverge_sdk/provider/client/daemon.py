"""The daemon a container's program connects to, one connection at a
time."""

from __future__ import annotations

from collections.abc import AsyncIterable, AsyncIterator
from typing import Protocol

from diverge_sdk.shared.containers.daemon.client import owned as client
from diverge_sdk.shared.containers.daemon.server import owned as server

__all__ = ["Daemon"]


class Daemon(Protocol):
    """What takes a daemon connection a container's program opened: the
    daemon's session for that connection, which the caller holds for the
    connection's life.

    Every time a program in the container dials its proxy's `/daemon`,
    the provider announces the connection under an id and this is asked
    for it. Taking it means handing back the stream of server frames the
    daemon sends on it; declining means handing back `None`, which
    finishes the provider's half with nothing and closes the program's
    socket. See `shared.containers.daemon` for the pair of channels a
    connection is.

    # Both directions

    `from_program` carries every client frame the program sends, in
    order, and ends when the program's socket ends; the iterable handed
    back carries every server frame the daemon sends, in order, and its
    end closes the program's socket. Neither side is read by anything
    between: the program mints the scopes and the channels, as a client
    of the daemon does, and the numbers mean nothing outside the
    connection.

    # The permissions are the container's

    Nothing here carries a credential, and the connection presents none:
    the session is served under the permissions the container's program
    declared at its registration, which the caller holds from the run's
    `Registrar` ask. Two connections of one container are two sessions,
    with scopes of their own. An agent container's and a tool
    container's alike: either run scope carries the connection."""

    async def connect(
        self, connection_id: int, from_program: AsyncIterator[client.Owned]
    ) -> AsyncIterable[server.Owned] | None:
        """Take the connection, or decline it.

        `None` declines: the provider finishes its half with nothing, and
        the program's socket is closed. Nothing is retried."""
        ...
