"""Opening an exposure."""

from __future__ import annotations

from typing import Literal

from diverge_sdk.wire.client.handle import Handle
from diverge_sdk.wire.frame import server as server_frame
from diverge_sdk.wire.frame.error import FrameError

from diverge_sdk.provider.endpoints import _one_shot
from ...server import response
from .. import request
from .exposing import Exposing

__all__ = ["ExecuteError", "Kinds", "execute"]

Kinds = Literal["provider", "unsupported", "already_exposed"]
"""The refusals an exposure that never opened is raised as, beside the
absence of an answer (`request`, `send`, `closed`, `frame`,
`unanswered`, `misrouted`, `response`): `provider`, the provider's own
words (`{"kind":"invalid"}`) as `refusal`; `unsupported`, it does not
expose; `already_exposed`, this identity exposes the path already."""

ExecuteError = _one_shot.ExecuteError
"""An exposure that never opened."""


async def execute(handle: Handle, frame: request.Frame) -> Exposing:
    """Expose `frame`'s path through the provider.

    The request goes out, and the scope's first frame decides:
    `exposed`, one of the three refusals, or a finish with nothing
    before it. On `exposed` what comes back is the `Exposing`: the
    scope, held. Every request the provider forwards is yielded by
    `Exposing.next`, to be answered here."""
    try:
        payload = request.encode(frame)
    except Exception as cause:
        raise ExecuteError("request") from cause
    try:
        scope = await handle.send_request(payload)
    except Exception as cause:
        raise ExecuteError("send") from cause
    ok = False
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
        if isinstance(answer, response.ErrorVariant):
            raise ExecuteError("provider", answer.error)
        if answer == "unsupported":
            raise ExecuteError("unsupported")
        if answer == "already_exposed":
            raise ExecuteError("already_exposed")
        ok = True
        return Exposing(handle, scope)
    finally:
        if not ok:
            scope.request_receiver.close()
            scope.response_receiver.close()
