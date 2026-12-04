"""The provider asking for a write's content."""

from __future__ import annotations

import struct
from typing import Annotated

from pydantic import Field

from diverge_sdk._model import Model
from diverge_sdk.wire.decode import DecodeError

__all__ = ["Request", "RequestError", "encode", "decode"]

WRITE_ID_LEN = 4
"""The bytes a write id occupies."""


class Request(Model):
    """Send the content for a write.

    Opened by the provider, on its own channel, in answer to a
    `write_path.request.Request` the client opened on one of its. It
    names the write because a client may have several in flight, and
    this channel is not the one the write arrived on: channels are
    numbered per SENDER, so the `write_id` belongs to the write instead
    of to either channel, which is what lets both ends read it."""

    write_id: Annotated[int, Field(ge=0, le=0xFFFF_FFFF)]
    """The write being asked about, quoted from the
    `write_path.request.Request` that opened it."""


class RequestError(DecodeError):
    """A content request that could not be read: a payload that was not
    four bytes, carrying however many there were. A `DecodeError` of
    kind `body`."""

    length: int
    """How many bytes the payload was."""

    def __init__(self, length: int) -> None:
        super().__init__("body")
        self.args = (f"write content request is {length} bytes, not {WRITE_ID_LEN}",)
        self.length = length


def encode(request: Request) -> bytes:
    """Four big-endian bytes. No serialization, because a fixed-width
    integer does not need one."""
    return struct.pack(">I", request.write_id)


def decode(data: bytes) -> Request:
    """The request out of its four bytes."""
    if len(data) != WRITE_ID_LEN:
        raise RequestError(len(data))
    return Request(write_id=struct.unpack(">I", data)[0])
