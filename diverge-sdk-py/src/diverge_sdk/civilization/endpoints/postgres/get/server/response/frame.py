"""What a server's response frame carries for a get."""

from __future__ import annotations

from typing import Literal

from pydantic import TypeAdapter

from diverge_sdk._model import Strict
from diverge_sdk.civilization.endpoints.postgres.mode import Mode
from diverge_sdk.shared import error as shared_error
from diverge_sdk.wire.decode import DecodeError, parse, split_tag
from diverge_sdk.wire.encode import json, tagged

__all__ = ["Frame", "FRAME", "ModeVariant", "UnauthorizedWithError", "ErrorVariant", "encode", "decode"]


class ModeVariant(Strict):
    """Which database the civilization serves: local, or remote with the URL, its
    password taken out. Tag `0`."""

    mode: Mode


class UnauthorizedWithError(Strict):
    """The authorizer gave no answer, so the request was not let
    through; nothing changed. The error says why. Tag `3`."""

    unauthorized_with_error: shared_error.Error


class ErrorVariant(Strict):
    """A failure. Tag `2`.

    See `shared.error.Error` for why it says so little."""

    error: shared_error.Error


Frame = ModeVariant | Literal["unauthorized"] | UnauthorizedWithError | ErrorVariant
"""A get's answer: the mode, unauthorized, or a failure.

A get is one question and one reply, so there is exactly one of these
per scope, before the finish that ends it. A payload leads with one byte
saying which - `0` for `Mode`, `1` for
`Unauthorized`, `3` for
`UnauthorizedWithError`, `2` for
`Error` - and the rest is that variant's own JSON: the
mode for the first, nothing for the bare answers, the error for the
last.

# Answers, and one failure

`Mode` is the ANSWER, and there is always one: the
civilization serves exactly one database, so a get never finds nothing. A
remote mode's URL comes back with its password taken out; the rest
of it is as the configuration gave it. An `Error` is
the absence of an answer: the civilization could not say, for whatever
reason it knows.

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

_MODE: TypeAdapter[Mode] = TypeAdapter(Mode)

MODE = 0
UNAUTHORIZED = 1
UNAUTHORIZED_WITH_ERROR = 3
ERROR = 2


def encode(frame: Frame) -> bytes:
    """A tag, then the variant's own JSON, if it has any."""
    if isinstance(frame, ModeVariant):
        return tagged(MODE, json(frame.mode, _MODE))
    if isinstance(frame, UnauthorizedWithError):
        return tagged(UNAUTHORIZED_WITH_ERROR, shared_error.encode(frame.unauthorized_with_error))
    if isinstance(frame, ErrorVariant):
        return tagged(ERROR, shared_error.encode(frame.error))
    return tagged(UNAUTHORIZED)


def decode(data: bytes) -> Frame:
    """A frame out of its payload: the tag, then the variant's own JSON,
    parsed as what the tag promised."""
    tag, rest = split_tag(data)
    if tag == MODE:
        return ModeVariant(mode=parse(_MODE, rest))
    if tag == UNAUTHORIZED:
        return "unauthorized"
    if tag == UNAUTHORIZED_WITH_ERROR:
        return UnauthorizedWithError(unauthorized_with_error=shared_error.decode(rest))
    if tag == ERROR:
        return ErrorVariant(error=shared_error.decode(rest))
    raise DecodeError("unexpected_tag", tag)
