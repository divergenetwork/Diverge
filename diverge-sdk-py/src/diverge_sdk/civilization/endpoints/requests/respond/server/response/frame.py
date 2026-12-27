"""What a server's response frame carries for requests respond."""

from __future__ import annotations

from typing import Literal

from pydantic import TypeAdapter

from diverge_sdk._model import Strict
from diverge_sdk.shared import error as shared_error

from diverge_sdk.wire.decode import DecodeError, split_tag
from diverge_sdk.wire.encode import tagged

__all__ = ["Frame", "FRAME", "UnauthorizedWithError", "ErrorVariant", "RESPONDED", "NOT_FOUND", "NOT_RESPONDABLE", "UNAUTHORIZED", "UNAUTHORIZED_WITH_ERROR", "ERROR", "encode", "decode"]


class UnauthorizedWithError(Strict):
    """The authorizer gave no answer, so the request was not let
    through; nothing changed. The error says why. Tag `5`."""

    unauthorized_with_error: shared_error.Error


class ErrorVariant(Strict):
    """A failure. Tag `4`.

    Nothing changed. See `shared.error.Error` for why it says so
    little."""

    error: shared_error.Error


Frame = Literal["responded", "not_found", "not_respondable", "unauthorized"] | UnauthorizedWithError | ErrorVariant
"""A respond's answer: the answer was taken, no pending request made of
the caller has the id, the request takes no answer, unauthorized, or a
failure.

A respond is one question and one reply, so there is exactly one of
these per scope, before the finish that ends it. A payload leads with
one byte saying which - `0` for `Responded`, `1` for
`NotFound`, `2` for
`NotRespondable`, `3` for
`Unauthorized`, `5` for
`UnauthorizedWithError`, `4` for
`Error` - and only the error carries anything after it.

# Answers, and one failure

`NotFound` and
`NotRespondable` are ANSWERS: the civilization
looked, and either no request pending made of the caller has the id
- none ever had it, it was answered already, its creator took it
back, or it is made of others - or one does and takes no answer. In
either case nothing changed. An `Error` is the absence
of an answer: the civilization could not take it, for whatever reason it
knows.

# Unauthorized

`Unauthorized` and
`UnauthorizedWithError` are answers
every endpoint has: the authorizer of whoever the request is served
for refused it, or gave no answer, and nothing was done. Either
comes alone, with nothing before it, then the finish. Nothing is
retried. See `authorizer`.

# As JSON

For a client that prints what the civilization answered: the variant,
snake case, over its payload - `{"error":...}` - and a bare variant
the string alone - `"responded"`, `"not_found"`. The wire is the tag
byte and the payload, never this."""

FRAME: TypeAdapter[Frame] = TypeAdapter(Frame)

RESPONDED = 0
"""Tag for `responded`."""
NOT_FOUND = 1
"""Tag for `not_found`."""
NOT_RESPONDABLE = 2
"""Tag for `not_respondable`."""
UNAUTHORIZED = 3
"""Tag for `unauthorized`."""
UNAUTHORIZED_WITH_ERROR = 5
"""Tag for `unauthorized_with_error`."""
ERROR = 4
"""Tag for `error`."""


def encode(frame: Frame) -> bytes:
    """A tag, then the variant's own JSON, if it has any."""
    if isinstance(frame, UnauthorizedWithError):
        return tagged(UNAUTHORIZED_WITH_ERROR, shared_error.encode(frame.unauthorized_with_error))
    if isinstance(frame, ErrorVariant):
        return tagged(ERROR, shared_error.encode(frame.error))
    return tagged({"responded": RESPONDED, "not_found": NOT_FOUND, "not_respondable": NOT_RESPONDABLE, "unauthorized": UNAUTHORIZED}[frame])


def decode(data: bytes) -> Frame:
    """A frame out of its payload: the tag, then the variant's own JSON,
    parsed as what the tag promised."""
    tag, rest = split_tag(data)
    if tag == RESPONDED:
        return "responded"
    if tag == NOT_FOUND:
        return "not_found"
    if tag == NOT_RESPONDABLE:
        return "not_respondable"
    if tag == UNAUTHORIZED:
        return "unauthorized"
    if tag == UNAUTHORIZED_WITH_ERROR:
        return UnauthorizedWithError(unauthorized_with_error=shared_error.decode(rest))
    if tag == ERROR:
        return ErrorVariant(error=shared_error.decode(rest))
    raise DecodeError("unexpected_tag", tag)
