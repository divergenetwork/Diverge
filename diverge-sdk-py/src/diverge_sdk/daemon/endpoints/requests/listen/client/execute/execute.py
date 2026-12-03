"""Opening the scope."""

from __future__ import annotations

from typing import TypeAlias

from diverge_sdk.daemon.client import Cancel, stream
from diverge_sdk.daemon.client.error import OpenError
from diverge_sdk.wire.client.handle import Handle

from ..server import response
from . import request

__all__ = ["OpenError", "ExecuteStream", "execute"]

ExecuteStream: TypeAlias = stream.ExecuteStream[response.Frame]
"""The stream: one `response.Frame` per response, ended by the daemon's
finish."""


async def execute(handle: Handle, frame: request.Frame) -> tuple[ExecuteStream, Cancel]:
    """Open the listen, and hand back the stream of what the caller is sent
    and the `Responder` it answers and ends it with. Nothing is read here:
    the first frame may be a refusal — see `response.Frame` — and is the
    stream's first item."""
    return await stream.execute_cancellable(handle, frame, request.encode, response.decode)
