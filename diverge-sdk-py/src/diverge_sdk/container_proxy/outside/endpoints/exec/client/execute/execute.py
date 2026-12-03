"""Opening the scope."""

from __future__ import annotations

from diverge_sdk.container_proxy.outside.client import _opening
from diverge_sdk.shared.containers.exec.request.request import Request
from diverge_sdk.wire.client.handle import Handle

from ..request import frame as request
from .error import ExecuteError
from .execute_handle import ExecuteHandle
from .execute_stream import ExecuteStream

__all__ = ["execute"]


async def execute(handle: Handle, command: Request) -> tuple[ExecuteStream, ExecuteHandle]:
    """Run `command` in the container: its output as a stream, and the
    handle that cancels it. Letting go of the stream before its finish
    sends the cancel, which kills the command too. The scope's inbox is
    let go of: the proxy opens no channel on an exec."""
    try:
        scope = await _opening.open(handle, lambda: request.encode(command))
    except _opening.Failure as failure:
        raise ExecuteError("send" if failure.kind == "send" else "request") from failure.__cause__
    scope.request_receiver.close()
    return ExecuteStream(scope.response_receiver), ExecuteHandle(handle, scope.scope)
