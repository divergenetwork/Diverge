"""Opening the scope."""

from __future__ import annotations

from diverge_sdk.daemon.client.error import OpenError
from diverge_sdk.provider.endpoints import _execute
from diverge_sdk.wire.client.handle import Handle

from .. import request
from .cancel import Cancel
from .sending import Sending

__all__ = ["execute"]


async def execute(handle: Handle, frame: request.Frame) -> Sending:
    """Send one message to one identity, and hand back the `Sending`
    whose `wait` reads its fate. The scope's requests are read by
    nobody: the provider opens no channel on a message. A request that
    would not encode or send is the `OpenError` of that kind."""
    try:
        payload = request.encode(frame)
    except Exception as cause:
        raise OpenError("request") from cause
    scope = await _execute.open(handle, payload)
    scope.request_receiver.close()
    return Sending(Cancel(handle, scope.scope), scope.response_receiver)
