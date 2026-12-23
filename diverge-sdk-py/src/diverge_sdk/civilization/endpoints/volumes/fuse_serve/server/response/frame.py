"""What a server's response frame carries for a volume FUSE serve."""

from __future__ import annotations

from typing import Literal

from pydantic import TypeAdapter

from diverge_sdk._model import Strict
from diverge_sdk.shared import error as shared_error
from diverge_sdk.shared.containers.response.volume_mode import VolumeMode
from diverge_sdk.wire.decode import DecodeError, parse, split_tag
from diverge_sdk.wire.encode import json, tagged

__all__ = ["Frame", "FRAME", "VolumeModeVariant", "ErrorVariant", "encode", "decode"]


class VolumeModeVariant(Strict):
    """The volume is in another mode: its name, and the mode it is in. Tag
    `4`."""

    volume_mode: VolumeMode


class ErrorVariant(Strict):
    """A failure. Tag `8`."""

    error: shared_error.Error


Frame = Literal["serving"] | Literal["mounted"] | Literal["fuse_served"] | Literal["held"] | VolumeModeVariant | Literal["unsupported"] | Literal["forbidden"] | Literal["not_found"] | ErrorVariant
"""Whether the volume is served: exactly one, first on the main stream.
After `Serving` the scope stays open and nothing more comes on the
main stream until the finish; after any other the finish follows at
once, and no channel is answered.

| the scope answers | means |
|-------------------|-------|
| `Serving` | the provider serves the volume, and the scope carries its asks |
| `Mounted` | a running container has the volume, and the provider serves no volume of its mode beside one |
| `FuseServed` | another serve holds the volume, and the provider serves a volume of its mode once |
| `Held` | another operation has the volume to itself |
| `VolumeMode` | the volume is in another mode than the request meant |
| `Unsupported` | the provider serves no volume of that mode |
| `Forbidden` | the caller holds no `fuse_serve` grant reaching the volume |
| `NotFound` | the civilization keeps no record of the provider, or the provider lists no such volume |
| `Error` | a failure, in the civilization's words or the provider's |

The five refusals after `Serving` are the provider's own, relayed as
it gave them: see `volumes.fuse_serve`."""

FRAME: TypeAdapter[Frame] = TypeAdapter(Frame)

SERVING = 0
MOUNTED = 1
FUSE_SERVED = 2
HELD = 3
VOLUME_MODE = 4
UNSUPPORTED = 5
FORBIDDEN = 6
NOT_FOUND = 7
ERROR = 8


def encode(frame: Frame) -> bytes:
    """A tag, then the variant's own JSON, if it has any."""
    if isinstance(frame, VolumeModeVariant):
        return tagged(VOLUME_MODE, json(frame.volume_mode))
    if isinstance(frame, ErrorVariant):
        return tagged(ERROR, shared_error.encode(frame.error))
    if frame == "serving":
        return tagged(SERVING)
    if frame == "mounted":
        return tagged(MOUNTED)
    if frame == "fuse_served":
        return tagged(FUSE_SERVED)
    if frame == "held":
        return tagged(HELD)
    if frame == "unsupported":
        return tagged(UNSUPPORTED)
    if frame == "forbidden":
        return tagged(FORBIDDEN)
    return tagged(NOT_FOUND)


def decode(data: bytes) -> Frame:
    """A frame out of its payload: the tag, then the variant's own JSON,
    parsed as what the tag promised."""
    tag, rest = split_tag(data)
    if tag == SERVING:
        return "serving"
    if tag == MOUNTED:
        return "mounted"
    if tag == FUSE_SERVED:
        return "fuse_served"
    if tag == HELD:
        return "held"
    if tag == VOLUME_MODE:
        return VolumeModeVariant(volume_mode=parse(VolumeMode, rest))
    if tag == UNSUPPORTED:
        return "unsupported"
    if tag == FORBIDDEN:
        return "forbidden"
    if tag == NOT_FOUND:
        return "not_found"
    if tag == ERROR:
        return ErrorVariant(error=shared_error.decode(rest))
    raise DecodeError("unexpected_tag", tag)
