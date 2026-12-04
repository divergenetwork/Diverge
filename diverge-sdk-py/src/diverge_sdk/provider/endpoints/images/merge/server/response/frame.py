"""What a server's response frame carries for an image merge."""

from __future__ import annotations

from typing import Literal

from pydantic import TypeAdapter

from diverge_sdk._model import Strict
from diverge_sdk.shared import error as shared_error
from diverge_sdk.wire.decode import DecodeError, split_tag
from diverge_sdk.wire.encode import tagged

from .... import _codec
from .merged import Merged, read_merged, write_merged

__all__ = ["Frame", "FRAME", "MergedVariant", "Exists", "ErrorVariant", "encode", "decode"]


class MergedVariant(Strict):
    """The new image is in the caller's Store. Tag `0`."""

    merged: Merged


class Exists(Strict):
    """The merge made a digest the caller already owns, and nothing was
    added: the digest. Tag `1`."""

    exists: str


class ErrorVariant(Strict):
    """A failure. Tag `7`."""

    error: shared_error.Error


Frame = (
    MergedVariant
    | Exists
    | Literal["not_found"]
    | Literal["platform_not_held"]
    | Literal["platform_repeated"]
    | Literal["insufficient_capacity"]
    | Literal["unsupported"]
    | ErrorVariant
)
"""The image merged; the word that the caller owns it already; a
refusal; or the news that the provider could not. One of these on
channel `0`, then the scope finishes. A payload leads with one byte
saying which (`0` `merged`, `1` `exists`, `2` `not_found`, `3`
`platform_not_held`, `4` `platform_repeated`, `5`
`insufficient_capacity`, `6` `unsupported`, `7` `error`) and the rest is
the merged image's or the digest's postcard, the error's JSON, or
nothing. The refusals are answers, not errors: each is something a
caller acts on."""

FRAME: TypeAdapter[Frame] = TypeAdapter(Frame)

MERGED = 0
EXISTS = 1
NOT_FOUND = 2
PLATFORM_NOT_HELD = 3
PLATFORM_REPEATED = 4
INSUFFICIENT_CAPACITY = 5
UNSUPPORTED = 6
ERROR = 7

_BARE: dict[str, int] = {
    "not_found": NOT_FOUND,
    "platform_not_held": PLATFORM_NOT_HELD,
    "platform_repeated": PLATFORM_REPEATED,
    "insufficient_capacity": INSUFFICIENT_CAPACITY,
    "unsupported": UNSUPPORTED,
}



def encode(frame: Frame) -> bytes:
    """The tag, then the postcard, the error's JSON, or nothing."""
    if isinstance(frame, MergedVariant):
        return _codec.payload(MERGED, frame.merged, write_merged)
    if isinstance(frame, Exists):
        return _codec.payload(EXISTS, frame.exists, _codec.write_string)
    if isinstance(frame, ErrorVariant):
        return _codec.error_payload(ERROR, frame.error)
    return tagged(_BARE[frame])


def decode(data: bytes) -> Frame:
    """A frame out of its payload; a tag that names no variant is
    `unexpected_tag`."""
    tag, rest = split_tag(data)
    if tag == MERGED:
        return MergedVariant(merged=_codec.body(rest, read_merged))
    if tag == EXISTS:
        return Exists(exists=_codec.body(rest, _codec.read_string))
    if tag == ERROR:
        return ErrorVariant(error=shared_error.decode(rest))
    if tag == NOT_FOUND:
        return "not_found"
    if tag == PLATFORM_NOT_HELD:
        return "platform_not_held"
    if tag == PLATFORM_REPEATED:
        return "platform_repeated"
    if tag == INSUFFICIENT_CAPACITY:
        return "insufficient_capacity"
    if tag == UNSUPPORTED:
        return "unsupported"
    raise DecodeError("unexpected_tag", tag)
