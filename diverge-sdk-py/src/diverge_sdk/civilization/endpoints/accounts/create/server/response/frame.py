"""What a server's response frame carries for accounts create."""

from __future__ import annotations

from typing import Literal

from pydantic import TypeAdapter

from diverge_sdk._model import Strict
from diverge_sdk.shared import error as shared_error

from diverge_sdk.wire.decode import DecodeError, split_tag
from diverge_sdk.wire.encode import tagged

__all__ = ["Frame", "FRAME", "UnauthorizedWithError", "ErrorVariant", "CREATED", "EXISTS", "AUTHORIZER_NOT_FOUND", "UNAUTHORIZED", "UNAUTHORIZED_WITH_ERROR", "ERROR", "encode", "decode"]


class UnauthorizedWithError(Strict):
    """The authorizer gave no answer, so the request was not let
    through; nothing changed. The error says why. Tag `5`."""

    unauthorized_with_error: shared_error.Error


class ErrorVariant(Strict):
    """A failure. Tag `4`.

    See `shared.error.Error` for
    why it says so little."""

    error: shared_error.Error


Frame = Literal["created", "exists", "authorizer_not_found", "unauthorized"] | UnauthorizedWithError | ErrorVariant
"""A create's answer: the account exists, one with its identity exists
already, no such authorizer, unauthorized, or a failure.

A create is one question and one reply, so there is exactly one of
these per scope, before the finish that ends it. A payload leads
with one byte saying which - `0` for `Created`, `1`
for `Exists`, `2` for `AuthorizerNotFound`, `3`
for `Unauthorized`, `5` for
`UnauthorizedWithError`, `4` for `Error` -
and the rest is that variant's own JSON: nothing for the bare
answers, the error for the last.

# Answers, and one failure

`Exists` and `AuthorizerNotFound` are ANSWERS:
the civilization looked, and the name or the identity is an account's
already, or the authorizer named is none it has, and in either case nothing
was created and nothing is retried. An `Error` is the
absence of an answer: the civilization could not create the account, for
whatever reason it knows.

# Unauthorized

`Unauthorized` and
`UnauthorizedWithError` are answers
every endpoint has: the authorizer of whoever the request is served
for refused it, or gave no answer, and nothing was done. Either
comes alone, with nothing before it, then the finish. Nothing is
retried. See `authorizer`.

# As JSON

For a client that prints what the civilization answered: the variant,
snake case, over its payload - `{"found":...}`, `{"error":...}` - and
a bare variant the string alone - `"not_found"`. The wire is the
tag byte and the payload, never this."""

FRAME: TypeAdapter[Frame] = TypeAdapter(Frame)



CREATED = 0
"""Tag for `created`."""
EXISTS = 1
"""Tag for `exists`."""
AUTHORIZER_NOT_FOUND = 2
"""Tag for `authorizer_not_found`."""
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
    return tagged({"created": CREATED, "exists": EXISTS, "authorizer_not_found": AUTHORIZER_NOT_FOUND, "unauthorized": UNAUTHORIZED}[frame])


def decode(data: bytes) -> Frame:
    """A frame out of its payload: the tag, then the variant's own JSON,
    parsed as what the tag promised."""
    tag, rest = split_tag(data)
    if tag == CREATED:
        return "created"
    if tag == EXISTS:
        return "exists"
    if tag == AUTHORIZER_NOT_FOUND:
        return "authorizer_not_found"
    if tag == UNAUTHORIZED:
        return "unauthorized"
    if tag == UNAUTHORIZED_WITH_ERROR:
        return UnauthorizedWithError(unauthorized_with_error=shared_error.decode(rest))
    if tag == ERROR:
        return ErrorVariant(error=shared_error.decode(rest))
    raise DecodeError("unexpected_tag", tag)
