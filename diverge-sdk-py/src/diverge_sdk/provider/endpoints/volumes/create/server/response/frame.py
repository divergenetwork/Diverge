"""What a server's response frame carries for a volume create."""

from __future__ import annotations

from typing import Literal

from pydantic import TypeAdapter

from diverge_sdk._model import Strict
from diverge_sdk.shared import error as shared_error
from diverge_sdk.wire.decode import DecodeError, split_tag
from diverge_sdk.wire.encode import tagged

__all__ = ["Frame", "FRAME", "ErrorVariant", "encode", "decode"]


class ErrorVariant(Strict):
    """A failure, in the provider's own words. Tag `4`. See
    `shared.error.Error` for why it says so little."""

    error: shared_error.Error


Frame = (
    Literal["created"]
    | Literal["insufficient_capacity"]
    | Literal["mode_unsupported"]
    | Literal["unsupported"]
    | ErrorVariant
)
"""The volume made, or why it was not. One frame, then the scope
finishes.

On the wire one tag byte, then the variant's own bytes (the error as
JSON, nothing for the rest):

- `0` `created`: The volume exists, at the size asked for.
- `1` `insufficient_capacity`: The provider cannot reserve that many
  bytes. Nothing changed.
- `2` `mode_unsupported`: The provider keeps no volume of the mode
  asked for (its `info` capability for the mode does not allow it).
  Nothing changed.
- `3` `unsupported`: The provider keeps no volumes: no mode is among
  its capabilities, see `info`, and every volume endpoint answers this.
  Nothing was looked at.
- `4` `error`: A failure, in the provider's own words."""

FRAME: TypeAdapter[Frame] = TypeAdapter(Frame)

CREATED = 0
INSUFFICIENT_CAPACITY = 1
MODE_UNSUPPORTED = 2
UNSUPPORTED = 3
ERROR = 4

_Unit = Literal["created", "insufficient_capacity", "mode_unsupported", "unsupported"]

_UNITS: dict[_Unit, int] = {
    "created": CREATED,
    "insufficient_capacity": INSUFFICIENT_CAPACITY,
    "mode_unsupported": MODE_UNSUPPORTED,
    "unsupported": UNSUPPORTED,
}


def encode(frame: Frame) -> bytes:
    """The tag, then the variant's own bytes."""
    if isinstance(frame, ErrorVariant):
        return tagged(ERROR, shared_error.encode(frame.error))
    return tagged(_UNITS[frame])


def decode(data: bytes) -> Frame:
    """A frame out of its payload: the tag, then the variant's own
    bytes; a tag that names no variant is `unexpected_tag`."""
    tag, rest = split_tag(data)
    if tag == ERROR:
        return ErrorVariant(error=shared_error.decode(rest))
    for unit, value in _UNITS.items():
        if value == tag:
            return unit
    raise DecodeError("unexpected_tag", tag)
