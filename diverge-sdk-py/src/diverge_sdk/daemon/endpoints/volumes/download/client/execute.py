"""Opening the scope and streaming the files out."""

from __future__ import annotations

from typing import TypeAlias

from diverge_sdk.daemon.client import stream
from diverge_sdk.daemon.client.error import OpenError
from diverge_sdk.wire.client.handle import Handle

from ..server import response
from . import request

__all__ = ["OpenError", "ExecuteStream", "execute"]

ExecuteStream: TypeAlias = stream.ExecuteStream[response.Frame]
"""The stream: one `response.Frame` per response, ended by the daemon's
finish."""


async def execute(handle: Handle, frame: request.Frame) -> ExecuteStream:
    """Open the download and hand back its stream, without reading anything:
    the daemon's first frame is the stream's. A finish with nothing before
    it is a directory with no file."""
    return await stream.execute(handle, frame, request.encode, response.decode)
