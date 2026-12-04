"""Opening the scope."""

from __future__ import annotations

from diverge_sdk.provider.endpoints import _execute
from diverge_sdk.wire.client.handle import Handle

from .. import request
from .cancel import Cancel
from .execute_stream import ExecuteStream

__all__ = ["execute"]


async def execute(handle: Handle, frame: request.Frame = None) -> tuple[ExecuteStream, Cancel]:
    """Listen for the messages sent to the caller, and keep listening.

    Reads nothing before returning: the provider's first frame is the
    first message, or a refusal, and both are the stream's. The stream
    ends at the provider's finish, which follows the `Cancel` sent or the
    connection ending. A request that would not send is the `send`
    `OpenError`."""
    scope = await _execute.open(handle, request.encode(frame))
    return ExecuteStream(scope), Cancel(handle, scope.scope)
