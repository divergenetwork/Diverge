"""What a server's response frame carries for a volume FUSE serve."""

from __future__ import annotations

from typing import Literal

from pydantic import TypeAdapter

from diverge_sdk._model import Strict
from diverge_sdk.shared import error as shared_error
from diverge_sdk.wire.decode import DecodeError, split_tag
from diverge_sdk.wire.encode import tagged
from diverge_sdk.shared.containers.response.volume_mode import VolumeMode
from diverge_sdk.wire.decode import parse
from diverge_sdk.wire.encode import json

__all__ = ["Frame", "FRAME", "VolumeModeVariant", "ErrorVariant", "encode", "decode"]


class VolumeModeVariant(Strict):
    """The volume is not in the mode the request meant it to have, and
    was not held: the refusal, as JSON. Tag `4`."""

    volume_mode: VolumeMode


class ErrorVariant(Strict):
    """A failure, in the provider's own words. Tag `6`. See
    `shared.error.Error` for why it says so little."""

    error: shared_error.Error


Frame = (
    Literal["serving"]
    | Literal["mounted"]
    | Literal["fuse_served"]
    | Literal["held"]
    | VolumeModeVariant
    | Literal["unsupported"]
    | ErrorVariant
)
"""The volume held for serving, or why it was not. One frame; on
`serving` the scope stays open, on anything else the scope finishes.

On the wire one tag byte, then the variant's own bytes (the data
variant's own, the error as JSON, nothing for the rest):

- `0` `serving`: The volume is held, and the provider answers the
  scope's asks from it until the scope ends.
- `1` `mounted`: The volume is mounted in a running container, and
  nothing was done; a caller stops the container and asks again.
- `2` `fuse_served`: A FUSE serve holds the volume, and nothing was
  done; a caller stops the FUSE serve and asks again.
- `3` `held`: Another operation (a stat, a read, a write, a filetree,
  an edit or a delete) has the volume to itself, and nothing was done; a
  caller waits for it to end and asks again.
- `4` `volume_mode`: The volume is in another mode than the one meant.
- `5` `unsupported`: The provider keeps no volumes: no mode is among
  its capabilities, see `info`, and every volume endpoint answers this.
  Nothing was looked at.
- `6` `error`: A failure, in the provider's own words."""

FRAME: TypeAdapter[Frame] = TypeAdapter(Frame)

SERVING = 0
MOUNTED = 1
FUSE_SERVED = 2
HELD = 3
VOLUME_MODE = 4
UNSUPPORTED = 5
ERROR = 6

_Unit = Literal["serving", "mounted", "fuse_served", "held", "unsupported"]

_UNITS: dict[_Unit, int] = {
    "serving": SERVING,
    "mounted": MOUNTED,
    "fuse_served": FUSE_SERVED,
    "held": HELD,
    "unsupported": UNSUPPORTED,
}


def encode(frame: Frame) -> bytes:
    """The tag, then the variant's own bytes."""
    if isinstance(frame, VolumeModeVariant):
        return tagged(VOLUME_MODE, json(frame.volume_mode))
    if isinstance(frame, ErrorVariant):
        return tagged(ERROR, shared_error.encode(frame.error))
    return tagged(_UNITS[frame])


def decode(data: bytes) -> Frame:
    """A frame out of its payload: the tag, then the variant's own
    bytes; a tag that names no variant is `unexpected_tag`."""
    tag, rest = split_tag(data)
    if tag == VOLUME_MODE:
        return VolumeModeVariant(volume_mode=parse(VolumeMode, rest))
    if tag == ERROR:
        return ErrorVariant(error=shared_error.decode(rest))
    for unit, value in _UNITS.items():
        if value == tag:
            return unit
    raise DecodeError("unexpected_tag", tag)
