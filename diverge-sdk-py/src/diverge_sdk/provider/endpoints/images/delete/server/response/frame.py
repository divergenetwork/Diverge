"""What a server's response frame carries for an image deletion."""

from __future__ import annotations

from typing import Literal

from pydantic import TypeAdapter

from diverge_sdk._model import Strict
from diverge_sdk.shared import error as shared_error
from diverge_sdk.wire.decode import DecodeError, split_tag
from diverge_sdk.wire.encode import tagged

from .... import _codec

__all__ = ["Frame", "FRAME", "ErrorVariant", "encode", "decode"]


class ErrorVariant(Strict):
    """A failure; a caller should assume the image is intact. Tag `3`."""

    error: shared_error.Error


Frame = (
    Literal["deleted"] | Literal["in_use"] | Literal["unsupported"] | ErrorVariant | Literal["platform_not_held"]
)
"""The image is gone, or the platforms named of it are; or a running
container runs it and it stays; or it is not gone for some other reason.
One of these on channel `0`, then the scope finishes. A payload leads
with one byte saying which (`0` `deleted`, `1` `in_use`, `2`
`unsupported`, `3` `error`, `4` `platform_not_held`) and for all but the
error there is nothing after it. In use is an answer, not an error."""

FRAME: TypeAdapter[Frame] = TypeAdapter(Frame)

DELETED = 0
IN_USE = 1
UNSUPPORTED = 2
ERROR = 3
PLATFORM_NOT_HELD = 4

_BARE: dict[str, int] = {
    "deleted": DELETED,
    "in_use": IN_USE,
    "unsupported": UNSUPPORTED,
    "platform_not_held": PLATFORM_NOT_HELD,
}


def encode(frame: Frame) -> bytes:
    """A tag, and for a failure the JSON after it."""
    if isinstance(frame, ErrorVariant):
        return _codec.error_payload(ERROR, frame.error)
    return tagged(_BARE[frame])


def decode(data: bytes) -> Frame:
    """A frame out of its payload; a tag that names no variant is
    `unexpected_tag`."""
    tag, rest = split_tag(data)
    if tag == DELETED:
        return "deleted"
    if tag == IN_USE:
        return "in_use"
    if tag == UNSUPPORTED:
        return "unsupported"
    if tag == ERROR:
        return ErrorVariant(error=shared_error.decode(rest))
    if tag == PLATFORM_NOT_HELD:
        return "platform_not_held"
    raise DecodeError("unexpected_tag", tag)
