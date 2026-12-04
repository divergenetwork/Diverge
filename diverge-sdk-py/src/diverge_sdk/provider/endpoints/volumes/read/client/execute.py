"""Performing a read: the file's bytes, as they arrive."""

from __future__ import annotations

from collections.abc import AsyncIterator
from typing import Literal

from diverge_sdk.wire.client.handle import Handle

from .... import _execute
from ..server import response
from . import request

__all__ = ["Kinds", "ExecuteStream", "ExecuteStreamError", "execute"]

Kinds = Literal["mounted", "fuse_served", "held", "unsupported", "refused"]
"""The answers that end a read as an error, beside the stream's own
kinds (`closed`, `frame`, `misrouted`, `response`): each refusal by its
own name, and `refused`, the provider's error, carried as `refusal`."""

ExecuteStreamError = _execute.ExecuteStreamError
"""Why the stream stopped short of the provider's finish: see
`Kinds`."""


def _terminal(frame: response.Frame) -> _execute.Terminated | None:
    if isinstance(frame, response.Body):
        return None
    if isinstance(frame, response.ErrorVariant):
        return _execute.Terminated("refused", frame.error)
    return _execute.Terminated(frame)


class ExecuteStream:
    """The file's bytes, one piece per body the provider sends, in order;
    joined, they are the file. Ends at the provider's finish, which
    follows the last piece; a refusal or the provider's error is raised
    as the `ExecuteStreamError` that ends it, with nothing after it.
    `close`, or leaving an `async for` early, lets go of the stream,
    which sends the read's cancel: the provider stops where it arrives.
    A stream nobody reads stalls its sender."""

    __slots__ = ("_inner",)

    def __init__(self, inner: _execute.ExecuteStream[response.Frame]) -> None:
        self._inner = inner

    @property
    def scope(self) -> int:
        """The scope's number."""
        return self._inner.scope

    def close(self) -> None:
        """Read nothing more, and cancel the read where it has not
        finished."""
        self._inner.close()

    async def recv(self) -> bytes | None:
        """The next piece, or `None` at the finish."""
        frame = await self._inner.recv()
        if frame is None:
            return None
        assert isinstance(frame, response.Body)
        return frame.body

    def __aiter__(self) -> AsyncIterator[bytes]:
        return self._iterate()

    async def _iterate(self) -> AsyncIterator[bytes]:
        try:
            while True:
                piece = await self.recv()
                if piece is None:
                    return
                yield piece
        finally:
            self.close()


async def execute(handle: Handle, frame: request.Frame) -> ExecuteStream:
    """Ask for one file out of a volume, and hand back its bytes as they
    come. Reads nothing before returning. A request that would not
    encode is the `request` `OpenError`, one that would not send the
    `send` one."""
    try:
        payload = request.encode(frame)
    except Exception as cause:
        raise _execute.OpenError("request") from cause
    scope = await _execute.open(handle, payload)
    return ExecuteStream(_execute.ExecuteStream(scope, response.decode, _terminal))
