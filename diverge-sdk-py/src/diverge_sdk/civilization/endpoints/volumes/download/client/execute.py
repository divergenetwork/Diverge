"""Opening the scope and streaming the files out."""

from __future__ import annotations

from typing import TypeAlias

from diverge_sdk.civilization.client import stream
from diverge_sdk.civilization.client.error import OpenError
from diverge_sdk.wire.client.handle import Handle

from ..server import response
from . import request

__all__ = ["OpenError", "ExecuteStream", "Item", "execute"]

Item: TypeAlias = response.Frame
"""One response of the download, owned: the `response.Frame`, its
chunk's body its own bytes. The Rust's `Item` is the frame with its
body copied out of the message it arrived in; a Python frame owns its
bytes already, so the two are one. As JSON, a chunk by its path and its
size, as `response.FRAME` writes it."""

ExecuteStream: TypeAlias = stream.ExecuteStream[Item]
"""The stream: one `Item` per response, ended by the civilization's finish."""


async def execute(handle: Handle, frame: request.Frame) -> ExecuteStream:
    """Open the download and hand back its stream, without reading anything:
    the civilization's first frame is the stream's. A finish with nothing before
    it is a directory with no file. Leaving the stream before its
    finish, or `close()`, sends its cancel: the civilization stops it where the
    cancel arrives."""
    return await stream.execute(handle, frame, request.encode, response.decode)
