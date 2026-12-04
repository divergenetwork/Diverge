"""Opening the scope, and reading whether it is held."""

from __future__ import annotations

import asyncio

from diverge_sdk.wire.client.handle import Handle
from diverge_sdk.wire.frame import server as server_frame
from diverge_sdk.wire.frame.error import FrameError

from ...server import response
from .. import request
from .error import ExecuteError
from .execute_handle import ExecuteHandle

__all__ = ["execute"]


async def execute(handle: Handle, frame: request.Frame) -> ExecuteHandle:
    """Open a read scope of the one image `frame` names on `handle`, read
    the provider's answer, and hold the scope where it is held.

    The first frame on the main stream answers the request: `held` is the
    `ExecuteHandle`, every ask on it answered on its own channel;
    `not_found`, `unsupported` and the provider's error are the
    `ExecuteError` of those kinds (`provider` for the error), the scope
    finishing behind them with no ask answered. A finish before any
    answer is `unanswered`. The scope's inbox is let go of, because the
    provider opens no channel on a read scope. There is no timeout: a
    provider that never answers is waited on until the connection ends,
    and that is `closed`."""
    try:
        payload = request.encode(frame)
    except Exception as cause:
        raise ExecuteError("request") from cause
    try:
        scope = await handle.send_request(payload)
    except Exception as cause:
        raise ExecuteError("send") from cause
    scope.request_receiver.close()
    held = False
    try:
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
        if isinstance(answer, response.Held):
            held = True
            return ExecuteHandle(handle, scope.scope, scope.response_receiver, answer.held.platforms)
        if isinstance(answer, response.ErrorVariant):
            raise ExecuteError("provider", answer.error)
        raise ExecuteError(answer)
    except asyncio.CancelledError:
        raise
    finally:
        if not held:
            # Not held: the finish behind the answer, if one comes, is read
            # by nobody, and nothing is cancelled.
            scope.response_receiver.disarm()
