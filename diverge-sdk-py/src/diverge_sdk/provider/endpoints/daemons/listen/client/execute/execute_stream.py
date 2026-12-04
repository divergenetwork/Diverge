"""A listen's messages, read."""

from __future__ import annotations

from collections.abc import AsyncIterator

from diverge_sdk.provider.endpoints import _execute
from diverge_sdk.wire.client.scope import Scope

from ...server import response

__all__ = ["ExecuteStream", "ExecuteStreamError"]

ExecuteStreamError = _execute.ExecuteStreamError
"""Why the stream stopped short of the provider's finish: `closed`,
`frame`, `misrouted`, `response`; or the two refusals, `unsupported`
(the provider relays no messages) and `already_open` (a listen is open
on this connection, or under this identity, already)."""


def _terminal(frame: response.Frame) -> _execute.Terminated | None:
    if frame == "unsupported":
        return _execute.Terminated("unsupported")
    if frame == "already_open":
        return _execute.Terminated("already_open")
    return None


class ExecuteStream:
    """The messages sent to the caller, each a `response.Message` as it is
    taken, until the provider's finish (after the cancel, or the
    connection ending). The refusals end it as its `ExecuteStreamError`.
    `close`, or leaving an `async for` early, lets go of it, which sends
    the listen's cancel."""

    __slots__ = ("_frames",)

    def __init__(self, scope: Scope) -> None:
        self._frames = _execute.ExecuteStream(scope, response.decode, _terminal)

    @property
    def scope(self) -> int:
        """The scope's number."""
        return self._frames.scope

    @property
    def terminated(self) -> bool:
        """Whether the stream has ended."""
        return self._frames.terminated

    def close(self) -> None:
        """Read nothing more, sending the cancel where the scope has not
        finished."""
        self._frames.close()

    async def recv(self) -> response.Message | None:
        """The next message, or `None` at the finish."""
        frame = await self._frames.recv()
        if isinstance(frame, response.MessageVariant):
            return frame.message
        return None

    def __aiter__(self) -> AsyncIterator[response.Message]:
        return self._iterate()

    async def _iterate(self) -> AsyncIterator[response.Message]:
        try:
            while True:
                message = await self.recv()
                if message is None:
                    return
                yield message
        finally:
            self.close()
