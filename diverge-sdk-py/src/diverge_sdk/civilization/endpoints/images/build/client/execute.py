"""Opening the scope and reading what the build says."""

from __future__ import annotations

from typing import TypeAlias

from diverge_sdk.civilization.client import stream
from diverge_sdk.civilization.client.error import OpenError
from diverge_sdk.wire.client.handle import Handle

from ..server import response
from . import request

__all__ = ["OpenError", "ExecuteStream", "execute"]

ExecuteStream: TypeAlias = stream.ExecuteStream[response.Frame]
"""The stream: one `response.Frame` per response, ended by the civilization's
finish."""


async def execute(handle: Handle, frame: request.Frame) -> ExecuteStream:
    """Ask the civilization to build the image, and hand back the stream of what it
    answers, without reading anything: zero or more lines of the build's
    output, then the one answer that ends it — see `response.Frame` — then
    the civilization's finish. The stream dropped before that finish sends the
    build's `Cancel` by itself, and the civilization stops the build where it
    arrives (see `cancel`)."""
    return await stream.execute(handle, frame, request.encode, response.decode)
