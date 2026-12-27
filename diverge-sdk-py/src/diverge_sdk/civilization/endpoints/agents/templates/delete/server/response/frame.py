"""What a server's response frame carries for an agent templates delete."""

from __future__ import annotations

from typing import Literal

from pydantic import TypeAdapter

from diverge_sdk._model import Strict
from diverge_sdk.shared import error as shared_error
from diverge_sdk.wire.decode import DecodeError, split_tag
from diverge_sdk.wire.encode import tagged

__all__ = [
    "Frame",
    "FRAME",
    "UnauthorizedWithError", "ErrorVariant",
    "DELETED",
    "NOT_FOUND",
    "IN_USE",
    "UNAUTHORIZED", "UNAUTHORIZED_WITH_ERROR",
    "ERROR",
    "encode",
    "decode",
]

DELETED = 0
NOT_FOUND = 1
IN_USE = 2
UNAUTHORIZED = 3
UNAUTHORIZED_WITH_ERROR = 5
ERROR = 4


class UnauthorizedWithError(Strict):
    """The authorizer gave no answer, so the request was not let
    through; nothing changed. The error says why. Tag `5`."""

    unauthorized_with_error: shared_error.Error


class ErrorVariant(Strict):
    """A failure. See `shared.error.Error` for why it says so little. Tag
    `4`."""

    error: shared_error.Error


Frame = Literal["deleted", "not_found", "in_use", "unauthorized"] | UnauthorizedWithError | ErrorVariant
"""A delete's answer: the template is deleted, no template has the id,
an agent was made from it, or a failure.

A delete is one question and one reply, so there is exactly one of these
per scope, before the finish that ends it. A payload leads with one byte
saying which - `0` for `Deleted`, `1` for
`NotFound`, `2` for `InUse`, `3` for
`Unauthorized`, `5` for
`UnauthorizedWithError`, `4` for
`Error` - and only the error carries anything after it.

# Three answers, one failure

`NotFound` and `InUse` are
ANSWERS: the civilization looked, and either no template of the caller's
has the id, or one does and an agent of the caller's was made from
it, and in either case nothing was deleted and nothing is retried
- the caller has the wrong id, or deletes the agents and asks
again. An `Error` is the absence of an answer: the
civilization could not delete the template, for whatever reason it
knows, and the template is as it was.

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


def encode(frame: Frame) -> bytes:
    """A tag, then the variant's own JSON, if it has any."""
    if isinstance(frame, UnauthorizedWithError):
        return tagged(UNAUTHORIZED_WITH_ERROR, shared_error.encode(frame.unauthorized_with_error))
    if isinstance(frame, ErrorVariant):
        return tagged(ERROR, shared_error.encode(frame.error))
    return tagged({"deleted": DELETED, "not_found": NOT_FOUND, "in_use": IN_USE, "unauthorized": UNAUTHORIZED}[frame])


def decode(data: bytes) -> Frame:
    """A frame out of its payload: the tag, then the variant's own JSON,
    parsed as what the tag promised."""
    tag, rest = split_tag(data)
    if tag == DELETED:
        return "deleted"
    if tag == NOT_FOUND:
        return "not_found"
    if tag == IN_USE:
        return "in_use"
    if tag == UNAUTHORIZED:
        return "unauthorized"
    if tag == UNAUTHORIZED_WITH_ERROR:
        return UnauthorizedWithError(unauthorized_with_error=shared_error.decode(rest))
    if tag == ERROR:
        return ErrorVariant(error=shared_error.decode(rest))
    raise DecodeError("unexpected_tag", tag)
