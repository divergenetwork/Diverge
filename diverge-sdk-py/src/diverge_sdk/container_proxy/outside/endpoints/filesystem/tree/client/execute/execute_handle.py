"""The one thing the server says to a running tree."""

from __future__ import annotations

from diverge_sdk.wire.client.handle import Handle

from ..channel_request import frame as channel_request

__all__ = ["ExecuteHandle"]


class ExecuteHandle:
    """A running tree: the handle and the scope's number, which is all
    that cancelling it needs. Ending a tree is something the server says
    rather than something that happens when a value is let go of: a
    destructor could not await it, could not report it failing, and could
    not be told to leave the tree running."""

    __slots__ = ("_handle", "_scope")

    def __init__(self, handle: Handle, scope: int) -> None:
        self._handle = handle
        self._scope = scope

    @property
    def scope(self) -> int:
        """The scope's number, as this end minted it."""
        return self._scope

    async def cancel(self) -> None:
        """Cancel the watch. The channel this opens is answered with a bare
        finish, read by nobody; what follows is the scope's own finish,
        which ends the stream. The wire's `SendError` where it would not
        go."""
        channel = await self._handle.send_channel_request(self._scope, channel_request.encode())
        channel.response_receiver.close()
