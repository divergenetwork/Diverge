"""A daemon connection, open."""

from __future__ import annotations

import asyncio

from diverge_sdk.wire.client.router import InvalidAuthorize
from diverge_sdk.wire.client.socket_handle import SocketHandle
from diverge_sdk.wire.handshake.peer import Peer

__all__ = ["Connected"]


class Connected:
    """A daemon reached through the provider: the handle that speaks the
    daemon protocol to it, the daemon as its handshake verified it, and
    the connection's end to wait for. The handle is used as any dialled
    daemon's is; `close` hangs up, as letting go of a socket would."""

    __slots__ = ("handle", "peer", "_run")

    handle: SocketHandle
    """The daemon, as a handle every daemon request is put on."""
    peer: Peer
    """The daemon at the far end, verified, proven to hold the key its
    token names."""

    def __init__(self, handle: SocketHandle, peer: Peer, run: asyncio.Task[InvalidAuthorize | None]) -> None:
        self.handle = handle
        self.peer = peer
        self._run = run

    async def ended(self) -> None:
        """Wait for the relayed connection to end, however it ends: the
        acceptor hanging up, the provider's connection going, or this end
        closing it."""
        await asyncio.wait([self._run])

    def is_ended(self) -> bool:
        """Whether the relayed connection has ended."""
        return self._run.done()

    def close(self) -> None:
        """Hang up: the connector's channel finished, and the scope let go
        of, which sends its cancel."""
        self.handle.close()
