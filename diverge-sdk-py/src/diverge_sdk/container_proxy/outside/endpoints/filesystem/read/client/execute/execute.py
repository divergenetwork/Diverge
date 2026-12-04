"""Opening the scope."""

from __future__ import annotations

from diverge_sdk.container_proxy.outside.client import _opening
from diverge_sdk.shared.containers.read.request.request import Request
from diverge_sdk.wire.client.handle import Handle

from ..request import frame as request
from .error import ExecuteError
from .execute_stream import ExecuteStream

__all__ = ["execute"]


async def execute(handle: Handle, path: list[str]) -> ExecuteStream:
    """Read the file at `path`, as components from the container's root.

    Reads nothing before returning: the proxy's first frame is the first
    piece, or the error, and both are the stream's. A zero-byte file is
    one empty piece; a finish with nothing before it is the proxy that
    could not serve the read, and the stream simply ends. The scope's
    inbox is let go of, because the proxy opens no channel on a read. A
    read ends by itself, so there is no handle: letting go of the stream
    is its cancel."""
    try:
        scope = await _opening.open(handle, lambda: request.encode(Request(path=path)))
    except _opening.Failure as failure:
        raise ExecuteError("send" if failure.kind == "send" else "request") from failure.__cause__
    scope.request_receiver.close()
    return ExecuteStream(scope.response_receiver)
