"""Opening the scope."""

from __future__ import annotations

from diverge_sdk.wire.client.handle import Handle
from diverge_sdk.wire.client.scope import Scope
from diverge_sdk.wire.frame import server as server_frame
from diverge_sdk.wire.frame.error import FrameError

from ...server import response
from .. import request
from .error import ExecuteError
from .execute_handle import ExecuteHandle

__all__ = ["execute"]


async def execute(handle: Handle, frame: request.Frame) -> ExecuteHandle:
    """Serve the subtree of the container the request names, and wait for
    the provider to say it is serving.

    One frame is read: `"serving"`, and the `ExecuteHandle` comes back
    holding the scope; an error is the `refused` `ExecuteError`, the
    provider's own words. Nothing else arrives on the scope until the
    finish (the answer to the cancel, or the container's end) which the
    handle reads.

    A serve that does not come back as a handle (refused, unreadable,
    the awaiting task cancelled) lets go of its scope, which sends the
    scope's cancel where it has not finished, as the Rust's dropped
    scope does."""
    try:
        payload = request.encode(frame)
    except Exception as cause:
        raise ExecuteError("request") from cause
    try:
        scope = await handle.send_request(payload)
    except Exception as cause:
        raise ExecuteError("send") from cause
    served = False
    try:
        await _serving(scope)
        served = True
        return ExecuteHandle(handle, scope)
    finally:
        if not served:
            scope.request_receiver.close()
            scope.response_receiver.close()


async def _serving(scope: Scope) -> None:
    """The first frame on the scope, read as the answer: `"serving"`
    returns; anything else is the `ExecuteError` of its kind."""
    data = await scope.response_receiver.recv()
    if data is None:
        raise ExecuteError("closed")
    try:
        envelope = server_frame.decode(data)
    except FrameError as cause:
        raise ExecuteError("frame") from cause
    if isinstance(envelope, server_frame.ResponseFinish):
        raise ExecuteError("unanswered")
    if not isinstance(envelope, server_frame.Response):
        raise ExecuteError("misrouted")
    try:
        answer = response.decode(envelope.payload)
    except Exception as cause:
        raise ExecuteError("response") from cause
    if isinstance(answer, response.ErrorVariant):
        raise ExecuteError("refused", answer.error)
