"""What a server's response frame carries for a requests listen."""

from __future__ import annotations

from typing import Literal

from pydantic import TypeAdapter

from diverge_sdk._model import Strict
from diverge_sdk.shared import error as shared_error
from diverge_sdk.wire.decode import DecodeError, parse, split_tag
from diverge_sdk.wire.encode import json, tagged

from .asked import Asked
from .withdrawn import Withdrawn

__all__ = ["Frame", "FRAME", "Request", "WithdrawnVariant", "ErrorVariant", "encode", "decode"]


class Request(Strict):
    """A request made of the caller. Tag `0`."""

    request: Asked


class WithdrawnVariant(Strict):
    """A request is wanted no more. Tag `1`."""

    withdrawn: Withdrawn


class ErrorVariant(Strict):
    """A failure. Tag `4`."""

    error: shared_error.Error


Frame = Request | WithdrawnVariant | Literal["already_open"] | Literal["forbidden"] | ErrorVariant
"""A request, a withdrawal, or the one refusal that ends the listen.

A listen is a stream with no end of its own: zero or more `Request`
and `Withdrawn`, in the order they happen, until the caller ends it. A
listen that is not opened is exactly one of `AlreadyOpen`, `Forbidden`
and `Error`, with nothing before it, then the finish.

A payload leads with one byte saying which, and the rest is that
variant's own JSON; a bare answer carries nothing after its tag.

# As JSON

For a client that prints what the daemon answered: the variant, snake
case, over its payload, and a bare variant the string alone. The wire
is the tag byte and the payload, never this."""

FRAME: TypeAdapter[Frame] = TypeAdapter(Frame)

REQUEST = 0
WITHDRAWN = 1
ALREADY_OPEN = 2
FORBIDDEN = 3
ERROR = 4


def encode(frame: Frame) -> bytes:
    """A tag, then the variant's own JSON, if it has any."""
    if isinstance(frame, Request):
        return tagged(REQUEST, json(frame.request))
    if isinstance(frame, WithdrawnVariant):
        return tagged(WITHDRAWN, json(frame.withdrawn))
    if isinstance(frame, ErrorVariant):
        return tagged(ERROR, shared_error.encode(frame.error))
    if frame == "already_open":
        return tagged(ALREADY_OPEN)
    return tagged(FORBIDDEN)


def decode(data: bytes) -> Frame:
    """A frame out of its payload: the tag, then the variant's own JSON,
    parsed as what the tag promised."""
    tag, rest = split_tag(data)
    if tag == REQUEST:
        return Request(request=parse(Asked, rest))
    if tag == WITHDRAWN:
        return WithdrawnVariant(withdrawn=parse(Withdrawn, rest))
    if tag == ALREADY_OPEN:
        return "already_open"
    if tag == FORBIDDEN:
        return "forbidden"
    if tag == ERROR:
        return ErrorVariant(error=shared_error.decode(rest))
    raise DecodeError("unexpected_tag", tag)
