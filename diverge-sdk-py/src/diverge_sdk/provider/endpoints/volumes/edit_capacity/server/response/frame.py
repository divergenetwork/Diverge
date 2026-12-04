"""What a server's response frame carries for an edit capacity request."""

from __future__ import annotations

from typing import Literal

from pydantic import Field, TypeAdapter

from diverge_sdk._model import Strict
from diverge_sdk.shared import error as shared_error
from diverge_sdk.wire import postcard
from diverge_sdk.wire.decode import DecodeError, split_tag
from diverge_sdk.wire.encode import tagged

from ..... import _postcard

__all__ = ["Frame", "FRAME", "Capacity", "ErrorVariant", "encode", "decode"]


class Capacity(Strict):
    """How many BYTES, as of now, the volume's size could be increased
    by: headroom, not a size; an edit states an absolute size, so a
    caller adds this to the volume's `bytes`. Tag `0`."""

    capacity: int = Field(ge=0, le=0xFFFF_FFFF_FFFF_FFFF)


class ErrorVariant(Strict):
    """A failure, in the provider's own words. Tag `2`. See
    `shared.error.Error` for why it says so little."""

    error: shared_error.Error


Frame = (
    Capacity
    | Literal["unsupported"]
    | ErrorVariant
)
"""How far the volume may grow, or why the provider cannot say. One
frame, then the scope finishes.

On the wire one tag byte, then the variant's own bytes (the data
variant's own, the error as JSON, nothing for the rest):

- `0` `capacity`: The number of bytes asked about.
- `1` `unsupported`: The provider keeps no volumes: no mode is among
  its capabilities, see `info`, and every volume endpoint answers this.
  Nothing was looked at.
- `2` `error`: A failure, in the provider's own words."""

FRAME: TypeAdapter[Frame] = TypeAdapter(Frame)

CAPACITY = 0
UNSUPPORTED = 1
ERROR = 2

_Unit = Literal["unsupported"]

_UNITS: dict[_Unit, int] = {
    "unsupported": UNSUPPORTED,
}


def _varint(reader: postcard.Reader) -> int:
    return reader.varint()


def encode(frame: Frame) -> bytes:
    """The tag, then the variant's own bytes."""
    if isinstance(frame, Capacity):
        return _postcard.Writer().u8(CAPACITY).varint(frame.capacity).finish()
    if isinstance(frame, ErrorVariant):
        return tagged(ERROR, shared_error.encode(frame.error))
    return tagged(_UNITS[frame])


def decode(data: bytes) -> Frame:
    """A frame out of its payload: the tag, then the variant's own
    bytes; a tag that names no variant is `unexpected_tag`."""
    tag, rest = split_tag(data)
    if tag == CAPACITY:
        return Capacity(capacity=_postcard.decode(rest, _varint))
    if tag == ERROR:
        return ErrorVariant(error=shared_error.decode(rest))
    for unit, value in _UNITS.items():
        if value == tag:
            return unit
    raise DecodeError("unexpected_tag", tag)
