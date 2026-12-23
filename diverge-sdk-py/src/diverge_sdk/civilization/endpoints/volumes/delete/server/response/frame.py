"""What a server's response frame carries for a delete."""

from __future__ import annotations

from typing import Literal

from pydantic import TypeAdapter

from diverge_sdk._model import Strict
from diverge_sdk.shared import error as shared_error
from diverge_sdk.wire.decode import DecodeError, split_tag
from diverge_sdk.wire.encode import tagged

__all__ = ["Frame", "FRAME", "ErrorVariant", "encode", "decode"]


class ErrorVariant(Strict):
    """A failure. Tag `4`.

    Nothing changed. See `shared.error.Error` for why it says so little."""

    error: shared_error.Error


Frame = Literal["deleted"] | Literal["not_found"] | Literal["in_use"] | Literal["forbidden"] | Literal["provided"] | ErrorVariant
"""A delete's answer: the volume is gone, no volume is the one named, the
volume is in use, forbidden, or a failure.

A delete is one question and one reply, so there is exactly one of
these per scope, before the finish that ends it. A payload leads with
one byte saying which — `0` for `Deleted`, `1` for `NotFound`, `2` for
`InUse`, `3` for `Forbidden`, `4` for `Error` — and only the error
carries anything after it.

# Answers, and one failure

`NotFound` and `InUse` are ANSWERS: the civilization looked, and either no
volume is the one named, or one is and an agent or a tool names it in
its mounts or a download, an upload or a transfer is on it now, and in
either case nothing changed and nothing is retried. An `Error` is the
absence of an answer: the civilization could not ask, or the provider
answered an error, in whichever's words, and the volume is to be
assumed intact.

# Forbidden

`Forbidden` is an answer every endpoint has: the account the request
is served for — the connection's — or the tool the request came from
holds no grant allowing what the request asks over what it names, and
nothing changed. Where the answer is a stream it comes as an error
does: exactly one, with nothing before it, then the finish. Nothing is
retried. See `grant`.

# As JSON

For a client that prints what the civilization answered: the variant, snake
case, over its payload — `{"found":…}`, `{"error":…}` — and a bare
variant the string alone — `"not_found"`. The wire is the tag byte and
the payload, never this."""

FRAME: TypeAdapter[Frame] = TypeAdapter(Frame)

DELETED = 0
NOT_FOUND = 1
IN_USE = 2
FORBIDDEN = 3
ERROR = 4
PROVIDED = 5


def encode(frame: Frame) -> bytes:
    """A tag, then the variant's own JSON, if it has any."""
    if isinstance(frame, ErrorVariant):
        return tagged(ERROR, shared_error.encode(frame.error))
    if frame == "deleted":
        return tagged(DELETED)
    if frame == "not_found":
        return tagged(NOT_FOUND)
    if frame == "in_use":
        return tagged(IN_USE)
    if frame == "forbidden":
        return tagged(FORBIDDEN)
    return tagged(PROVIDED)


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
    if tag == FORBIDDEN:
        return "forbidden"
    if tag == PROVIDED:
        return "provided"
    if tag == ERROR:
        return ErrorVariant(error=shared_error.decode(rest))
    raise DecodeError("unexpected_tag", tag)
