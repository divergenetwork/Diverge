"""Opening the scope."""

from __future__ import annotations

from diverge_sdk.container_proxy.outside.client import _opening
from diverge_sdk.shared.containers.terminal.open import Open
from diverge_sdk.wire.client.handle import Handle

from ..request import frame as request
from .error import ExecuteError
from .execute_handle import ExecuteHandle
from .execute_stream import ExecuteStream

__all__ = ["execute"]


async def execute(handle: Handle, size: Open) -> tuple[ExecuteStream, ExecuteHandle]:
    """Open a terminal at `size`: its output as a stream, and the handle
    that writes its stdin, resizes it and cancels it. Letting go of the
    stream before its finish sends the cancel, which kills the shell
    too."""
    try:
        scope = await _opening.open(handle, lambda: request.encode(size))
    except _opening.Failure as failure:
        raise ExecuteError("send" if failure.kind == "send" else "request") from failure.__cause__
    scope.request_receiver.close()
    return ExecuteStream(scope.response_receiver), ExecuteHandle(handle, scope.scope)
