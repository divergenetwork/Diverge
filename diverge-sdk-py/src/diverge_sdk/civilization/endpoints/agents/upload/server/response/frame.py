"""What a server's response frame carries for an upload."""

from __future__ import annotations

from typing import Literal

from pydantic import TypeAdapter

from diverge_sdk._model import Strict
from diverge_sdk.shared import error as shared_error
from diverge_sdk.wire.decode import DecodeError, split_tag
from diverge_sdk.wire.encode import tagged

__all__ = ["Frame", "FRAME", "UnauthorizedWithError", "ErrorVariant", "UPLOADED", "NOT_FOUND", "UNAUTHORIZED", "UNAUTHORIZED_WITH_ERROR", "ERROR", "encode", "decode"]


class UnauthorizedWithError(Strict):
    """The authorizer gave no answer, so the request was not let
    through; nothing changed. The error says why. Tag `4`."""

    unauthorized_with_error: shared_error.Error


class ErrorVariant(Strict):
    """A failure. Tag `3`. Nothing changed. See `shared.error.Error` for
    why it says so little."""

    error: shared_error.Error


Frame = Literal["uploaded", "not_found", "unauthorized"] | UnauthorizedWithError | ErrorVariant
"""An upload's answer: the files are in place, no agent is the one
named, unauthorized, or a failure.

An upload is one question and one reply, sent once every content channel
has finished, so there is exactly one of these per scope, before the
finish that ends it. A payload leads with one byte saying which - `0`
for `Uploaded`, `1` for `NotFound`,
`2` for `Unauthorized`, `4` for
`UnauthorizedWithError`, `3` for
`Error` - and only the error carries anything after it.

# Answers, and one failure

`NotFound` is an ANSWER: the civilization looked, and no
agent is the one named, and nothing was asked for and nothing
landed. An `Error` is the absence of an answer: a
content channel ended in an error, a path was never finished, the
container could not take the file, whatever the civilization knows; a file
is at its path whole or as it was, never the half between, and files
that landed before the failure stay.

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

UPLOADED = 0
NOT_FOUND = 1
UNAUTHORIZED = 2
UNAUTHORIZED_WITH_ERROR = 4
ERROR = 3

_BARE: dict[str, int] = {"uploaded": UPLOADED, "not_found": NOT_FOUND, "unauthorized": UNAUTHORIZED}


def encode(frame: Frame) -> bytes:
    """A tag, and, for the error alone, that variant's own JSON."""
    if isinstance(frame, UnauthorizedWithError):
        return tagged(UNAUTHORIZED_WITH_ERROR, shared_error.encode(frame.unauthorized_with_error))
    if isinstance(frame, ErrorVariant):
        return tagged(ERROR, shared_error.encode(frame.error))
    return tagged(_BARE[frame])


def decode(data: bytes) -> Frame:
    """A frame out of its payload: the tag, then the error's JSON where
    the tag promises one."""
    tag, rest = split_tag(data)
    if tag == UPLOADED:
        return "uploaded"
    if tag == NOT_FOUND:
        return "not_found"
    if tag == UNAUTHORIZED:
        return "unauthorized"
    if tag == UNAUTHORIZED_WITH_ERROR:
        return UnauthorizedWithError(unauthorized_with_error=shared_error.decode(rest))
    if tag == ERROR:
        return ErrorVariant(error=shared_error.decode(rest))
    raise DecodeError("unexpected_tag", tag)
