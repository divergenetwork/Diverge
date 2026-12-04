"""What a server's response frame carries for an image build."""

from __future__ import annotations

from typing import Literal

from pydantic import TypeAdapter

from diverge_sdk._model import Strict
from diverge_sdk.shared import error as shared_error
from diverge_sdk.wire.decode import DecodeError, split_tag
from diverge_sdk.wire.encode import tagged

from .... import _codec
from .built import Built, read_built, write_built
from .exists import Exists, read_exists, write_exists

__all__ = ["Frame", "FRAME", "Output", "BuiltVariant", "ExistsVariant", "ErrorVariant", "encode", "decode"]


class Output(Strict):
    """A line of the build's output, as the build tool wrote it: text,
    shown and not parsed. Tag `0`."""

    output: str


class BuiltVariant(Strict):
    """The image is in the caller's Store. Tag `1`."""

    built: Built


class ExistsVariant(Strict):
    """The build produced a digest the caller already owns, and nothing
    was added. Tag `2`."""

    exists: Exists


class ErrorVariant(Strict):
    """A failure; the output before it says more. Tag `6`."""

    error: shared_error.Error


Frame = (
    Output
    | BuiltVariant
    | ExistsVariant
    | Literal["insufficient_capacity"]
    | Literal["context_held"]
    | Literal["unsupported"]
    | ErrorVariant
    | Literal["platform_unsupported"]
)
"""A line the build said; the image built; the word that the caller owns
it already; a refusal; or the news that the provider could not build it.
Zero or more `output` frames, then exactly one of the rest, then the
finish. A payload leads with one byte saying which (`0` `output`, `1`
`built`, `2` `exists`, `3` `insufficient_capacity`, `4` `context_held`,
`5` `unsupported`, `6` `error`, `7` `platform_unsupported`) and the rest
is the line's postcard, the image's postcard, the error's JSON, or
nothing. The refusals are answers, not errors: `insufficient_capacity`,
the Store has no room; `context_held`, something holds the volume the
context names; `unsupported`, no Store, or a Store that does not build;
`platform_unsupported`, a platform named is not one the provider builds
for. Nothing exists after any of them."""

FRAME: TypeAdapter[Frame] = TypeAdapter(Frame)

OUTPUT = 0
BUILT = 1
EXISTS = 2
INSUFFICIENT_CAPACITY = 3
CONTEXT_HELD = 4
UNSUPPORTED = 5
ERROR = 6
PLATFORM_UNSUPPORTED = 7

_BARE: dict[str, int] = {
    "insufficient_capacity": INSUFFICIENT_CAPACITY,
    "context_held": CONTEXT_HELD,
    "unsupported": UNSUPPORTED,
    "platform_unsupported": PLATFORM_UNSUPPORTED,
}


def encode(frame: Frame) -> bytes:
    """The tag, then the postcard, the error's JSON, or nothing."""
    if isinstance(frame, Output):
        return _codec.payload(OUTPUT, frame.output, _codec.write_string)
    if isinstance(frame, BuiltVariant):
        return _codec.payload(BUILT, frame.built, write_built)
    if isinstance(frame, ExistsVariant):
        return _codec.payload(EXISTS, frame.exists, write_exists)
    if isinstance(frame, ErrorVariant):
        return _codec.error_payload(ERROR, frame.error)
    return tagged(_BARE[frame])


def decode(data: bytes) -> Frame:
    """A frame out of its payload; a tag that names no variant is
    `unexpected_tag`."""
    tag, rest = split_tag(data)
    if tag == OUTPUT:
        return Output(output=_codec.body(rest, _codec.read_string))
    if tag == BUILT:
        return BuiltVariant(built=_codec.body(rest, read_built))
    if tag == EXISTS:
        return ExistsVariant(exists=_codec.body(rest, read_exists))
    if tag == INSUFFICIENT_CAPACITY:
        return "insufficient_capacity"
    if tag == CONTEXT_HELD:
        return "context_held"
    if tag == UNSUPPORTED:
        return "unsupported"
    if tag == ERROR:
        return ErrorVariant(error=shared_error.decode(rest))
    if tag == PLATFORM_UNSUPPORTED:
        return "platform_unsupported"
    raise DecodeError("unexpected_tag", tag)
