"""Opening the scope."""

from __future__ import annotations

from diverge_sdk.provider.endpoints import _execute
from diverge_sdk.wire.client.handle import Handle

from ...server import response
from .. import request
from .cancel import Cancel
from .execute_stream import ExecuteStream, terminal

__all__ = ["execute"]


async def execute(handle: Handle, frame: request.Frame) -> tuple[ExecuteStream, Cancel]:
    """Announce the caller, and keep the announcement while the scope is
    open: the stream, read to wait for its end, and the `Cancel` that
    ends it, after which the caller leaves the listing. A request that
    would not send is the `send` `OpenError`."""
    scope = await _execute.open(handle, request.encode(frame))
    return _execute.ExecuteStream(scope, response.decode, terminal), Cancel(handle, scope.scope)
