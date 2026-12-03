"""Opening the scope and reading it until the cancel, or the end."""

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
    """Open the scope and hand back its stream and its `Cancel`, without
    reading anything: the daemon's first frame is the stream's. The stream
    ends at the daemon's finish, which a cancel provokes; a client that
    wants the listing once reads to `Listed` and cancels."""
    return await stream.execute_cancellable(handle, frame, request.encode, response.decode)
