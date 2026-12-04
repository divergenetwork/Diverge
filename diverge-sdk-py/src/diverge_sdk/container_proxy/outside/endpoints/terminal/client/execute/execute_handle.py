"""Writing to a terminal."""

from __future__ import annotations

from diverge_sdk.shared.containers.terminal.open import Open
from diverge_sdk.wire.client.handle import Handle

from ..channel_request import frame as channel_request

__all__ = ["ExecuteHandle"]


class ExecuteHandle:
    """The way into a terminal while its output streams: each call one
    channel request, resolving once the proxy has done it. Copies share
    the scope."""

    __slots__ = ("_handle", "_scope")

    def __init__(self, handle: Handle, scope: int) -> None:
        self._handle = handle
        self._scope = scope

    @property
    def scope(self) -> int:
        """The scope's number."""
        return self._scope

    async def stdin(self, data: bytes) -> None:
        """Write `data` to the terminal."""
        await self._send(channel_request.Stdin(stdin=data))

    async def resize(self, size: Open) -> None:
        """Set the terminal's size."""
        await self._send(channel_request.Resize(resize=size))

    async def cancel(self) -> None:
        """Kill the shell: the proxy finishes the scope."""
        await self._send("cancel")

    async def _send(self, frame: channel_request.Frame) -> None:
        # The proxy finishes the channel once it has done what was
        # asked: waiting for that is what keeps the next in order.
        channel = await self._handle.send_channel_request(self._scope, channel_request.encode(frame))
        while await channel.response_receiver.recv() is not None:
            pass
