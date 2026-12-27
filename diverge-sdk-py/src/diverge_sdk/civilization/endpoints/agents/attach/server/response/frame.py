"""What a server's response frame carries for an attach."""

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
    "ATTACHED",
    "NOT_FOUND",
    "TEMPLATE_NOT_FOUND",
    "UNAUTHORIZED", "UNAUTHORIZED_WITH_ERROR",
    "ERROR",
    "encode",
    "decode",
]

ATTACHED = 0
NOT_FOUND = 1
TEMPLATE_NOT_FOUND = 2
UNAUTHORIZED = 3
UNAUTHORIZED_WITH_ERROR = 5
ERROR = 4


class UnauthorizedWithError(Strict):
    """The authorizer gave no answer, so the request was not let
    through; nothing changed. The error says why. Tag `5`."""

    unauthorized_with_error: shared_error.Error


class ErrorVariant(Strict):
    """A failure. The agent was not given the tool, and never saw it. See
    `shared.error.Error` for why it says so little. Tag `4`."""

    error: shared_error.Error


Frame = Literal["attached", "not_found", "template_not_found", "unauthorized"] | UnauthorizedWithError | ErrorVariant
"""An attach's answer: the agent has the tool, no agent is the one
named, no template is, or a failure.

It is one question and one reply, so there is exactly one of these per
scope, before the finish that ends it. A payload leads with one byte
saying which: `0` for `Attached`, `1` for
`NotFound`, `2` for
`TemplateNotFound`, `3` for
`Unauthorized`, `5` for
`UnauthorizedWithError`, `4` for
`Error`. Only the error carries anything after it.

# Answers, and one failure

`NotFound` and
`TemplateNotFound` are ANSWERS: the
civilization looked, and the agent or the template is none it has, and
nothing is retried.
An `Error` is the absence of an answer: the civilization
could not make the change, for whatever reason it knows.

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
    return tagged({"attached": ATTACHED, "not_found": NOT_FOUND, "template_not_found": TEMPLATE_NOT_FOUND, "unauthorized": UNAUTHORIZED}[frame])


def decode(data: bytes) -> Frame:
    """A frame out of its payload: the tag, then the variant's own JSON,
    parsed as what the tag promised."""
    tag, rest = split_tag(data)
    if tag == ATTACHED:
        return "attached"
    if tag == NOT_FOUND:
        return "not_found"
    if tag == TEMPLATE_NOT_FOUND:
        return "template_not_found"
    if tag == UNAUTHORIZED:
        return "unauthorized"
    if tag == UNAUTHORIZED_WITH_ERROR:
        return UnauthorizedWithError(unauthorized_with_error=shared_error.decode(rest))
    if tag == ERROR:
        return ErrorVariant(error=shared_error.decode(rest))
    raise DecodeError("unexpected_tag", tag)
