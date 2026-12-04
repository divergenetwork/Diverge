"""What a server's response frame carries for a volume stat."""

from __future__ import annotations

from typing import Literal

from pydantic import TypeAdapter

from diverge_sdk._model import Strict
from diverge_sdk.shared import error as shared_error
from diverge_sdk.wire.decode import DecodeError, split_tag
from diverge_sdk.wire.encode import tagged

from ..... import _postcard

from .stat import Stat, read_stat, write_stat

__all__ = ["Frame", "FRAME", "StatVariant", "ErrorVariant", "encode", "decode"]


class StatVariant(Strict):
    """The volume, examined: see `Stat`. Tag `0`."""

    stat: Stat


class ErrorVariant(Strict):
    """A failure, in the provider's own words. Tag `5`. See
    `shared.error.Error` for why it says so little."""

    error: shared_error.Error


Frame = (
    StatVariant
    | Literal["mounted"]
    | Literal["fuse_served"]
    | Literal["held"]
    | Literal["unsupported"]
    | ErrorVariant
)
"""The volume examined, or why it was not. One frame, then the scope
finishes.

On the wire one tag byte, then the variant's own bytes (the data
variant's own, the error as JSON, nothing for the rest):

- `0` `stat`: The volume, examined.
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
- `5` `error`: A failure, in the provider's own words."""

FRAME: TypeAdapter[Frame] = TypeAdapter(Frame)

STAT = 0
MOUNTED = 1
FUSE_SERVED = 2
HELD = 3
UNSUPPORTED = 4
ERROR = 5

_Unit = Literal["mounted", "fuse_served", "held", "unsupported"]

_UNITS: dict[_Unit, int] = {
    "mounted": MOUNTED,
    "fuse_served": FUSE_SERVED,
    "held": HELD,
    "unsupported": UNSUPPORTED,
}


def encode(frame: Frame) -> bytes:
    """The tag, then the variant's own bytes."""
    if isinstance(frame, StatVariant):
        return tagged(STAT, _postcard.encode(frame.stat, write_stat))
    if isinstance(frame, ErrorVariant):
        return tagged(ERROR, shared_error.encode(frame.error))
    return tagged(_UNITS[frame])


def decode(data: bytes) -> Frame:
    """A frame out of its payload: the tag, then the variant's own
    bytes; a tag that names no variant is `unexpected_tag`."""
    tag, rest = split_tag(data)
    if tag == STAT:
        return StatVariant(stat=_postcard.decode(rest, read_stat))
    if tag == ERROR:
        return ErrorVariant(error=shared_error.decode(rest))
    for unit, value in _UNITS.items():
        if value == tag:
            return unit
    raise DecodeError("unexpected_tag", tag)
