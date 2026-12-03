"""Opening the scope."""

from __future__ import annotations

from collections.abc import Callable

from diverge_sdk.container_proxy.outside.client import _opening
from diverge_sdk.shared.containers.frontend.request import Head
from diverge_sdk.wire.client.handle import Handle

from ..request import frame as request
from .error import ExecuteError
from .execute_handle import ExecuteHandle
from .execute_stream import ExecuteStream

__all__ = ["execute"]


async def execute(handle: Handle, head: Head) -> tuple[ExecuteStream, ExecuteHandle]:
    """Open a frontend request with `head`: the answer as a stream, and
    the handle that writes its body and cancels it. Letting go of the
    stream before its finish sends the cancel, which drops the request
    too."""
    return await open(handle, lambda: request.encode(head))


async def open(handle: Handle, encode: Callable[[], bytes]) -> tuple[ExecuteStream, ExecuteHandle]:  # noqa: A001
    """Open the scope the payload `encode` makes opens: a frontend
    request's, or an API request's, which is one beneath another prefix
    and under another tag. The answer as a stream, and the handle that
    writes. The Rust's crate-private `open`, outside this module's
    `__all__`."""
    try:
        scope = await _opening.open(handle, encode)
    except _opening.Failure as failure:
        raise ExecuteError("send" if failure.kind == "send" else "request") from failure.__cause__
    scope.request_receiver.close()
    return ExecuteStream(scope.response_receiver), ExecuteHandle(handle, scope.scope)
