"""What a server's response frame carries for a volume edit."""

from __future__ import annotations

from typing import Literal

from pydantic import TypeAdapter

from diverge_sdk._model import Strict
from diverge_sdk.shared import error as shared_error
from diverge_sdk.wire.decode import DecodeError, split_tag
from diverge_sdk.wire.encode import tagged

__all__ = ["Frame", "FRAME", "ErrorVariant", "encode", "decode"]


class ErrorVariant(Strict):
    """A failure, in the provider's own words. Tag `8`. See
    `shared.error.Error` for why it says so little."""

    error: shared_error.Error


Frame = (
    Literal["edited"]
    | Literal["insufficient_capacity"]
    | Literal["content_too_large"]
    | Literal["mode_unsupported"]
    | Literal["mounted"]
    | Literal["fuse_served"]
    | Literal["held"]
    | Literal["unsupported"]
    | ErrorVariant
    | Literal["provided"]
)
"""The change made, or why it was not. One frame, then the scope
finishes.

On the wire one tag byte, then the variant's own bytes (the error as
JSON, nothing for the rest):

- `0` `edited`: The volume has the change asked for.
- `1` `insufficient_capacity`: The provider cannot reserve that many
  bytes. Nothing changed.
- `2` `content_too_large`: The volume holds more than the size asked
  for, so it cannot be shrunk to it. The size is as it was.
- `3` `mode_unsupported`: The provider keeps no volume of the mode
  asked for (its `info` capability for the mode does not allow it).
  Nothing changed.
- `4` `mounted`: The volume is mounted in a running container, and
  nothing was done; a caller stops the container and asks again.
- `5` `fuse_served`: A FUSE serve holds the volume, and nothing was
  done; a caller stops the FUSE serve and asks again.
- `6` `held`: Another operation (a stat, a read, a write, a filetree,
  an edit or a delete) has the volume to itself, and nothing was done; a
  caller waits for it to end and asks again.
- `7` `unsupported`: The provider keeps no volumes: no mode is among
  its capabilities, see `info`, and every volume endpoint answers this.
  Nothing was looked at.
- `8` `error`: A failure, in the provider's own words.
- `9` `provided`: The volume is one the provider provides as it is,
  which a caller may not delete or edit. Nothing changed."""

FRAME: TypeAdapter[Frame] = TypeAdapter(Frame)

EDITED = 0
INSUFFICIENT_CAPACITY = 1
CONTENT_TOO_LARGE = 2
MODE_UNSUPPORTED = 3
MOUNTED = 4
FUSE_SERVED = 5
HELD = 6
UNSUPPORTED = 7
ERROR = 8
PROVIDED = 9

_Unit = Literal["edited", "insufficient_capacity", "content_too_large", "mode_unsupported", "mounted", "fuse_served", "held", "unsupported", "provided"]

_UNITS: dict[_Unit, int] = {
    "edited": EDITED,
    "insufficient_capacity": INSUFFICIENT_CAPACITY,
    "content_too_large": CONTENT_TOO_LARGE,
    "mode_unsupported": MODE_UNSUPPORTED,
    "mounted": MOUNTED,
    "fuse_served": FUSE_SERVED,
    "held": HELD,
    "unsupported": UNSUPPORTED,
    "provided": PROVIDED,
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
