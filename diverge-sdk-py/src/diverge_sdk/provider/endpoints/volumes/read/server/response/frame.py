"""What a server's response frame carries for a volume read."""

from __future__ import annotations

from typing import Literal

from pydantic import TypeAdapter

from diverge_sdk._model import Strict
from diverge_sdk.shared import error as shared_error
from diverge_sdk.wire.decode import DecodeError, split_tag
from diverge_sdk.wire.encode import tagged

__all__ = ["Frame", "FRAME", "Body", "ErrorVariant", "encode", "decode"]


class Body(Strict):
    """A piece of the file, as it is:
    `shared.containers.read.response.Frame`, each at most `CHUNK_SIZE`.
    Tag `0`."""

    body: bytes


class ErrorVariant(Strict):
    """A failure, in the provider's own words. Tag `5`. See
    `shared.error.Error` for why it says so little."""

    error: shared_error.Error


Frame = (
    Body
    | Literal["mounted"]
    | Literal["fuse_served"]
    | Literal["held"]
    | Literal["unsupported"]
    | ErrorVariant
)
"""A piece of the file, or why it was not read. Bodies, in order, each
appended to the ones before, then the finish: that was the whole file.
A refusal or an error is the first and only response, then the finish.

On the wire one tag byte, then the variant's own bytes (the data
variant's own, the error as JSON, nothing for the rest):

- `0` `body`:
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

BODY = 0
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
    if isinstance(frame, Body):
        return tagged(BODY, frame.body)
    if isinstance(frame, ErrorVariant):
        return tagged(ERROR, shared_error.encode(frame.error))
    return tagged(_UNITS[frame])


def decode(data: bytes) -> Frame:
    """A frame out of its payload: the tag, then the variant's own
    bytes; a tag that names no variant is `unexpected_tag`."""
    tag, rest = split_tag(data)
    if tag == BODY:
        return Body(body=rest)
    if tag == ERROR:
        return ErrorVariant(error=shared_error.decode(rest))
    for unit, value in _UNITS.items():
        if value == tag:
            return unit
    raise DecodeError("unexpected_tag", tag)
