"""The mount scope, held for the proxy's life."""

from __future__ import annotations

from diverge_sdk.wire.client.handle import Handle

__all__ = ["ExecuteHandle"]


class ExecuteHandle:
    """The scope of one mount, which the server answers on.

    The server opens no channel on a mount: the two methods here answer
    the channels the mount opens, by the proxy's own channel numbers.
    Copies share the scope.

    Letting go of it does nothing: no frame is sent. Nothing unmounts a
    mount; its scope lives as long as the proxy does."""

    __slots__ = ("_handle", "_scope")

    def __init__(self, handle: Handle, scope: int) -> None:
        self._handle = handle
        self._scope = scope

    @property
    def scope(self) -> int:
        """The scope's number, as this end minted it."""
        return self._scope

    async def respond(self, channel: int, payload: bytes) -> None:
        """One answer on a channel the mount opened, by its number. The
        wire's `SendError` where it would not go."""
        await self._handle.send_channel_response(self._scope, channel, payload)

    async def finish(self, channel: int) -> None:
        """The end of the answers on a channel the mount opened."""
        await self._handle.send_channel_response_finish(self._scope, channel)
