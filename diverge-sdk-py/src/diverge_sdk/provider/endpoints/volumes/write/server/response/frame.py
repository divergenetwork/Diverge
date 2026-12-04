"""What a server's response frame carries for a volume write."""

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
    Literal["written"]
    | Literal["mounted"]
    | Literal["fuse_served"]
    | Literal["held"]
    | Literal["unsupported"]
    | ErrorVariant
)
"""The file landed, or it did not. One frame, then the finish: once the
content channel has finished, or at once for a write refused before the
content was asked for (a volume the caller cannot see, one that
something holds, a parent that is not a directory). `mounted`,
`fuse_served` and `held` are answers, not errors: the caller stops the
container, stops the FUSE serve, or waits, and asks again.

On the wire one tag byte, then the variant's own bytes (the error as
JSON, nothing for the rest):

- `0` `written`:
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

WRITTEN = 0
MOUNTED = 1
FUSE_SERVED = 2
HELD = 3
UNSUPPORTED = 4
ERROR = 5

_Unit = Literal["written", "mounted", "fuse_served", "held", "unsupported"]

_UNITS: dict[_Unit, int] = {
    "written": WRITTEN,
    "mounted": MOUNTED,
    "fuse_served": FUSE_SERVED,
    "held": HELD,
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
