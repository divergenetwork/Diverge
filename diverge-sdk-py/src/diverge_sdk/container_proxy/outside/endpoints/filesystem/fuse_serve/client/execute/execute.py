"""Opening the scope."""

from __future__ import annotations

from diverge_sdk.container_proxy.outside.client import _opening
from diverge_sdk.wire.client.handle import Handle

from ...server.response import frame as response
from ..request import frame as request
from .error import ExecuteError
from .execute_handle import ExecuteHandle

__all__ = ["execute"]


async def execute(handle: Handle, path: list[str]) -> ExecuteHandle:
    """Serve the directory at `path`, as components from the container's
    root, and wait for the proxy to say it is serving.

    One frame is read: `"serving"`, and the `ExecuteHandle` comes back
    holding the scope; an error is `refused`, the proxy's own words.
    Nothing else arrives on the scope until the finish that answers the
    cancel, which the handle reads. The scope's inbox is let go of,
    because the proxy opens no channel on a FUSE serve; a stray one is
    dropped where it lands rather than growing forever."""
    try:
        scope = await _opening.open(handle, lambda: request.encode(request.Frame(path=path)))
        scope.request_receiver.close()
        payload = _opening.answer(await scope.response_receiver.recv())
    except _opening.Failure as failure:
        raise ExecuteError(failure.kind) from failure.__cause__
    try:
        frame = response.decode(payload)
    except Exception as cause:
        raise ExecuteError("response") from cause
    if isinstance(frame, response.ErrorVariant):
        raise ExecuteError("refused", frame.error)
    return ExecuteHandle(handle, scope.scope, scope.response_receiver)
