"""Opening the scope and reading its one answer."""

from __future__ import annotations

import asyncio
from typing import Literal

from diverge_sdk.shared import error as shared_error
from diverge_sdk.wire.client.handle import Handle
from diverge_sdk.wire.client.scope import Scope
from diverge_sdk.wire.frame import server as server_frame
from diverge_sdk.wire.frame.error import FrameError

from ...server import response
from .. import request
from .asks import Asks, refuse
from .execute_handle import ExecuteHandle

__all__ = ["execute", "execute_attended", "ExecuteError", "ExecuteErrorKind"]

ExecuteErrorKind = Literal[
    "send", "request", "closed", "frame", "unanswered", "misrouted", "response", "not_found", "not_attached", "forbidden", "civilization"
]
"""Why a connect did not connect."""

_SAYS: dict[ExecuteErrorKind, str] = {
    "send": "the request never went out",
    "request": "tools connect request did not serialize",
    "closed": "connection ended before the connect answered",
    "frame": "tools connect answer did not decode",
    "unanswered": "the connect finished without an answer",
    "misrouted": "a frame arrived that does not belong on the main stream",
    "response": "tools connect answer did not parse",
    "not_found": "no tool is the one named",
    "not_attached": "the agent named does not have the tool attached",
    "forbidden": "the account is not allowed to connect to the tool",
    "civilization": "the civilization could not serve the tool",
}


class ExecuteError(Exception):
    """A connect that did not connect.

    Seven of the kinds are this end's view of something going wrong: the
    request never went out (`send`) or would not serialize (`request`);
    the connection ended before anything came back (`closed`); what came
    back was not a frame (`frame`); the scope finished without an answer
    (`unanswered`); a frame arrived that does not belong on the main
    stream (`misrouted`); the response did not parse (`response`). The
    last four are the civilization saying so itself, and they are the only
    ones that mean the exchange worked: no tool is the one named
    (`not_found`), the agent named does not have it attached
    (`not_attached`), the account is not allowed (`forbidden`), or the
    civilization could not serve the tool, a container that would not start
    (`civilization`, its error in `error`). The parser's or the
    sender's own error is the cause."""

    kind: ExecuteErrorKind
    """Which."""
    error: shared_error.Error
    """The civilization's own error, on `civilization`; `None` otherwise."""

    def __init__(self, kind: ExecuteErrorKind, error: shared_error.Error = None) -> None:
        super().__init__(_SAYS[kind])
        self.kind = kind
        self.error = error


_refusing: set[asyncio.Task[None]] = set()
"""The connects whose asks are being refused, held so that no such task
is collected while it runs."""


async def execute(handle: Handle, frame: request.Frame) -> ExecuteHandle:
    """Open a connect on `handle` and read the civilization's one answer: the
    `ExecuteHandle` when the tool is connected, holding what the civilization
    told of the tool, its image, its template and its server's name,
    else the `ExecuteError` saying why it is not.

    What the civilization asks on the connect is answered here, on a task of
    its own, as a caller that serves no message answers it: every
    message `not_connected`, every cancel nothing. So a connect made by
    hand takes no message, and the civilization's asks never go untaken. A
    caller that delivers the messages to the agent the connect is for
    uses `execute_attended`."""
    tool, asks = await execute_attended(handle, frame)
    task = asyncio.get_running_loop().create_task(refuse(asks))
    _refusing.add(task)
    task.add_done_callback(_refusing.discard)
    return tool


async def execute_attended(handle: Handle, frame: request.Frame) -> tuple[ExecuteHandle, Asks]:
    """Open a connect as `execute` does, and hand back beside the tool
    everything the civilization asks on it (`Asks`) for the caller to serve:
    the messages the tool sends the agent the connect is held for, and
    their cancels. The caller takes each ask as it comes, as the rules
    of `Asks` state."""
    try:
        payload = request.encode(frame)
    except Exception as cause:
        raise ExecuteError("request") from cause
    try:
        scope = await handle.send_request(payload)
    except Exception as cause:
        raise ExecuteError("send") from cause
    try:
        told = await _connected(scope)
    except BaseException:
        # No connect: the scope is let go of whole, as the Rust drops
        # it. Its asks are read by nobody, and its answer, where it is
        # not over, is cancelled.
        scope.request_receiver.close()
        scope.response_receiver.close()
        raise
    asks = Asks(scope.request_receiver, handle, scope.scope)
    return ExecuteHandle(handle, scope, told.image, told.template, told.name), asks


async def _connected(scope: Scope) -> response.Told:
    """The scope's one answer, read: what `connected` tells, else the
    `ExecuteError` of what came instead."""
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
    if isinstance(answer, response.Connected):
        return answer.connected
    # Any other answer is the scope's only one: its finish follows, and
    # nothing is left to stop.
    scope.response_receiver.disarm()
    if isinstance(answer, response.ErrorVariant):
        raise ExecuteError("civilization", answer.error)
    raise ExecuteError(answer)
