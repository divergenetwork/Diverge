"""Cancelling an exec."""

from __future__ import annotations

from diverge_sdk.wire.client.handle import Handle

from ..channel_request import frame as channel_request

__all__ = ["ExecuteHandle"]


class ExecuteHandle:
    """The way to cancel a command while its output streams. Copies share
    the scope."""

    __slots__ = ("_handle", "_scope")

    def __init__(self, handle: Handle, scope: int) -> None:
        self._handle = handle
        self._scope = scope

    @property
    def scope(self) -> int:
        """The scope's number."""
        return self._scope

    async def cancel(self) -> None:
        """Cancel the command: the proxy kills it and finishes the scope.
        The cancel's own channel is answered by a bare finish, read by
        nobody. The wire's `SendError` where it would not go."""
        channel = await self._handle.send_channel_request(self._scope, channel_request.encode())
        channel.response_receiver.close()
