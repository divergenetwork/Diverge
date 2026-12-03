"""The daemon, reached through the proxy."""

from __future__ import annotations

import asyncio

from diverge_sdk.wire.client.router import InvalidAuthorize
from diverge_sdk.wire.client.socket_handle import SocketHandle
from diverge_sdk.wire.connection import Connection

from .error import Error
from .inside_port import url

__all__ = ["daemon_url"]

_DAEMON = "/daemon"
"""The path the proxy serves the daemon protocol on."""

_routers: set[asyncio.Task[InvalidAuthorize | None]] = set()
"""The routers reading the daemon connections, held so that none is
collected while it runs."""


def daemon_url() -> str:
    """Where the program dials the daemon: the proxy, on the loopback."""
    return url(_DAEMON, "ws")


async def dial() -> SocketHandle:
    """Dial the daemon through the proxy, and hold the connection: what
    `Client.daemon` does.

    What comes back is a handle of the daemon protocol's own wire, on
    which every endpoint's `client.execute` under `daemon.endpoints` runs
    as it would for any client: the program mints scopes and channels,
    the daemon answers, and the proxy carries every frame between them.
    No credential is presented and none is asked for (the connection is
    served under the permissions the container's program declared in its
    `register` answer, and the proxy is the trust boundary) so there is no
    handshake, and the first frame on the socket is the first request. The
    router that reads the socket runs as a task of its own until the
    socket closes; `SocketHandle.close` ends the connection."""
    from diverge_sdk.daemon.endpoints import cancels

    try:
        connection = await Connection.open(daemon_url())
    except Exception as cause:
        raise Error("daemon_dial") from cause
    handle, router = SocketHandle.open(connection, cancels)
    task = asyncio.get_running_loop().create_task(router.run())
    _routers.add(task)
    task.add_done_callback(_routers.discard)
    return handle
