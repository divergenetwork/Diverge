"""What a server's response frame carries for a stat."""

from __future__ import annotations

from typing import Literal

from pydantic import TypeAdapter

from diverge_sdk._model import Strict
from diverge_sdk.shared import error as shared_error
from diverge_sdk.wire.decode import DecodeError, parse, split_tag
from diverge_sdk.wire.encode import json, tagged

from .stat import Stat

__all__ = ["Frame", "FRAME", "StatVariant", "ErrorVariant", "encode", "decode"]


class StatVariant(Strict):
    """The two numbers, as of the walk: see `Stat`. Tag `0`."""

    stat: Stat


class ErrorVariant(Strict):
    """A failure. Tag `4`.

    See `shared.error.Error` for why it says so little."""

    error: shared_error.Error


Frame = StatVariant | Literal["not_found"] | Literal["held"] | Literal["forbidden"] | ErrorVariant
"""A stat's answer: the two numbers, no volume is the one named, the
volume is held, forbidden, or a failure.

A stat is one question and one reply, so there is exactly one of these
per scope, before the finish that ends it. A payload leads with one
byte saying which — `0` for `Stat`, `1` for `NotFound`, `2` for
`Held`, `3` for `Forbidden`, `4` for `Error` — and the rest is that
variant's own JSON: the stat for the first, nothing for the bare
answers, the error for the last.

# Answers, and one failure

`NotFound` and `Held` are ANSWERS: the civilization looked, and no volume is
the one named, or a running container has it or a download, an upload
or a transfer is on it, and in either case nothing was walked and
nothing is retried; a held volume is asked about again once it is
free. An `Error` is the absence of an answer: the civilization could not
ask, or the provider could not finish the walk, in whichever's words.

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

STAT = 0
NOT_FOUND = 1
HELD = 2
FORBIDDEN = 3
ERROR = 4


def encode(frame: Frame) -> bytes:
    """A tag, then the variant's own JSON, if it has any."""
    if isinstance(frame, StatVariant):
        return tagged(STAT, json(frame.stat))
    if isinstance(frame, ErrorVariant):
        return tagged(ERROR, shared_error.encode(frame.error))
    if frame == "not_found":
        return tagged(NOT_FOUND)
    if frame == "held":
        return tagged(HELD)
    return tagged(FORBIDDEN)


def decode(data: bytes) -> Frame:
    """A frame out of its payload: the tag, then the variant's own JSON,
    parsed as what the tag promised."""
    tag, rest = split_tag(data)
    if tag == STAT:
        return StatVariant(stat=parse(Stat, rest))
    if tag == NOT_FOUND:
        return "not_found"
    if tag == HELD:
        return "held"
    if tag == FORBIDDEN:
        return "forbidden"
    if tag == ERROR:
        return ErrorVariant(error=shared_error.decode(rest))
    raise DecodeError("unexpected_tag", tag)
