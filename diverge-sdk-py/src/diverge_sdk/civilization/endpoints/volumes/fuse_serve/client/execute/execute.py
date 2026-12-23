"""Opening the scope."""

from __future__ import annotations

import asyncio

from diverge_sdk.provider.endpoints.volumes.fuse_serve.client.execute import ExecuteHandle
from diverge_sdk.wire.client.handle import Handle
from diverge_sdk.wire.frame import server as server_frame

from ...server import response
from .. import request
from .error import ExecuteError

__all__ = ["execute"]


async def execute(handle: Handle, frame: request.Frame) -> ExecuteHandle:
    """Have the civilization serve the volume the request names, and wait for
    it to say it is serving.

    One frame is read: `serving`, and the `ExecuteHandle` comes back
    holding the scope; every other answer is its own `ExecuteError`.
    Nothing else arrives on the scope until its finish, which the handle
    reads. There is no timeout: a civilization that never answers is waited on
    until the connection ends."""
    try:
        payload = request.encode(frame)
    except Exception as cause:
        raise ExecuteError("request") from cause
    try:
        scope = await handle.send_request(payload)
    except Exception as cause:
        raise ExecuteError("send") from cause
    try:
        data = await scope.response_receiver.recv()
    except asyncio.CancelledError:
        # Let go of before the answer: the scope is let go of, which
        # sends its cancel.
        scope.response_receiver.close()
        raise
    if data is None:
        raise ExecuteError("closed")
    try:
        envelope = server_frame.decode(data)
    except Exception as cause:
        scope.response_receiver.close()
        raise ExecuteError("frame") from cause
    if isinstance(envelope, server_frame.ResponseFinish):
        raise ExecuteError("unanswered")
    if not isinstance(envelope, server_frame.Response):
        scope.response_receiver.close()
        raise ExecuteError("misrouted")
    try:
        answer = response.decode(envelope.payload)
    except Exception as cause:
        scope.response_receiver.close()
        raise ExecuteError("response") from cause
    if answer == "serving":
        return ExecuteHandle(handle, scope)
    # Any other answer is followed by the finish alone: taken and let go
    # of, as a one-answer exchange's is.
    scope.request_receiver.close()
    scope.response_receiver.disarm()
    if isinstance(answer, response.VolumeModeVariant):
        raise ExecuteError("volume_mode", answer.volume_mode)
    if isinstance(answer, response.ErrorVariant):
        raise ExecuteError("civilization", answer.error)
    raise ExecuteError(answer)
