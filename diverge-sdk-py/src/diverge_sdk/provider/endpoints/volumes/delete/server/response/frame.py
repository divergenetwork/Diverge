"""What a server's response frame carries for a volume delete."""

from __future__ import annotations

from typing import Literal

from pydantic import TypeAdapter

from diverge_sdk._model import Strict
from diverge_sdk.shared import error as shared_error
from diverge_sdk.wire.decode import DecodeError, split_tag
from diverge_sdk.wire.encode import tagged

__all__ = ["Frame", "FRAME", "ErrorVariant", "encode", "decode"]


class ErrorVariant(Strict):
    """A failure, in the provider's own words. Tag `5`. See
    `shared.error.Error` for why it says so little."""

    error: shared_error.Error


Frame = (
    Literal["deleted"]
    | Literal["mounted"]
    | Literal["fuse_served"]
    | Literal["held"]
    | Literal["unsupported"]
    | ErrorVariant
    | Literal["provided"]
)
"""The volume destroyed, or why it was not. One frame, then the scope
finishes.

On the wire one tag byte, then the variant's own bytes (the error as
JSON, nothing for the rest):

- `0` `deleted`: The volume is gone.
- `1` `mounted`: The volume is mounted in a running container, and
  nothing was done; a caller stops the container and asks again.
- `2` `fuse_served`: A FUSE serve holds the volume, and nothing was
  done; a caller stops the FUSE serve and asks again.
- `3` `held`: Another operation (a stat, a read, a write, a filetree,
  an edit or a delete) has the volume to itself, and nothing was done; a
  caller waits for it to end and asks again.
- `4` `unsupported`: The provider keeps no volumes: no mode is among
  its capabilities, see `info`, and every volume endpoint answers this.
  Nothing was looked at.
- `5` `error`: A failure, in the provider's own words.
- `6` `provided`: The volume is one the provider provides as it is,
  which a caller may not delete or edit. Nothing changed."""

FRAME: TypeAdapter[Frame] = TypeAdapter(Frame)

DELETED = 0
MOUNTED = 1
FUSE_SERVED = 2
HELD = 3
UNSUPPORTED = 4
ERROR = 5
PROVIDED = 6

_Unit = Literal["deleted", "mounted", "fuse_served", "held", "unsupported", "provided"]

_UNITS: dict[_Unit, int] = {
    "deleted": DELETED,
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
