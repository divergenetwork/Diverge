"""What a server's response frame carries for an image build."""

from __future__ import annotations

from typing import Literal

from pydantic import TypeAdapter

from diverge_sdk._model import Strict
from diverge_sdk.shared import error as shared_error
from diverge_sdk.wire.decode import DecodeError, parse, split_tag
from diverge_sdk.wire.encode import json, tagged

from .built import Built
from .exists import Exists

__all__ = ["Frame", "FRAME", "Output", "BuiltVariant", "ExistsVariant", "ErrorVariant", "encode", "decode"]


class Output(Strict):
    """A line of the build's output, as the build tool wrote it. Tag `0`."""

    output: str


class BuiltVariant(Strict):
    """The image is in the civilization's Store on the provider. Tag `1`."""

    built: Built


class ExistsVariant(Strict):
    """The build produced a digest owned already, and nothing was added. Tag
    `2`."""

    exists: Exists


class ErrorVariant(Strict):
    """A failure, in the civilization's words or the provider's. Tag `8`."""

    error: shared_error.Error


Frame = Output | BuiltVariant | ExistsVariant | Literal["insufficient_capacity"] | Literal["context_held"] | Literal["unsupported"] | Literal["forbidden"] | Literal["not_found"] | ErrorVariant | Literal["platform_unsupported"]
"""A line the build said, or the one answer that ends it.

A build is a stream with an end: zero or more `Output` frames, each a
line the provider's build tool wrote, as it wrote them; then exactly
one of the others; then the finish, and nothing after it. The rules:

1. **Judged first.** A request the caller's grants do not allow is
   answered `Forbidden`, and a provider the civilization keeps no record of,
   or a context volume the provider does not list, `NotFound`, with no
   output before either: nothing was asked of the provider.
2. **Then the provider's own answers, relayed.** `Built`: the image is
   in the civilization's Store on the provider. `Exists`: the build produced
   a digest owned there already, and nothing was added.
   `InsufficientCapacity`: the Store has no room. `ContextHeld`:
   something holds the context volume. `Unsupported`: the provider has
   no Store. The three refusals come with no output before them, and
   after each of them nothing exists.
3. **Or a failure.** `Error`: the provider is not connected, the build
   failed, or the exchange broke. The output before it says what the
   build said.

Each line of output is text for a person: nothing promises what the
lines say, how many there are, or that there are any."""

FRAME: TypeAdapter[Frame] = TypeAdapter(Frame)

_OUTPUT: TypeAdapter[str] = TypeAdapter(str)

OUTPUT = 0
BUILT = 1
EXISTS = 2
INSUFFICIENT_CAPACITY = 3
CONTEXT_HELD = 4
UNSUPPORTED = 5
FORBIDDEN = 6
NOT_FOUND = 7
ERROR = 8
PLATFORM_UNSUPPORTED = 9


def encode(frame: Frame) -> bytes:
    """A tag, then the variant's own JSON, if it has any."""
    if isinstance(frame, Output):
        return tagged(OUTPUT, json(frame.output, _OUTPUT))
    if isinstance(frame, BuiltVariant):
        return tagged(BUILT, json(frame.built))
    if isinstance(frame, ExistsVariant):
        return tagged(EXISTS, json(frame.exists))
    if isinstance(frame, ErrorVariant):
        return tagged(ERROR, shared_error.encode(frame.error))
    if frame == "insufficient_capacity":
        return tagged(INSUFFICIENT_CAPACITY)
    if frame == "context_held":
        return tagged(CONTEXT_HELD)
    if frame == "unsupported":
        return tagged(UNSUPPORTED)
    if frame == "forbidden":
        return tagged(FORBIDDEN)
    if frame == "not_found":
        return tagged(NOT_FOUND)
    return tagged(PLATFORM_UNSUPPORTED)


def decode(data: bytes) -> Frame:
    """A frame out of its payload: the tag, then the variant's own JSON,
    parsed as what the tag promised."""
    tag, rest = split_tag(data)
    if tag == OUTPUT:
        return Output(output=parse(_OUTPUT, rest))
    if tag == BUILT:
        return BuiltVariant(built=parse(Built, rest))
    if tag == EXISTS:
        return ExistsVariant(exists=parse(Exists, rest))
    if tag == INSUFFICIENT_CAPACITY:
        return "insufficient_capacity"
    if tag == CONTEXT_HELD:
        return "context_held"
    if tag == UNSUPPORTED:
        return "unsupported"
    if tag == FORBIDDEN:
        return "forbidden"
    if tag == NOT_FOUND:
        return "not_found"
    if tag == ERROR:
        return ErrorVariant(error=shared_error.decode(rest))
    if tag == PLATFORM_UNSUPPORTED:
        return "platform_unsupported"
    raise DecodeError("unexpected_tag", tag)
