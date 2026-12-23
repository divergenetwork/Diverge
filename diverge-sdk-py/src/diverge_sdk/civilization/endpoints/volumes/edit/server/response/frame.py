"""What a server's response frame carries for an edit."""

from __future__ import annotations

from typing import Literal

from pydantic import TypeAdapter

from diverge_sdk._model import Strict
from diverge_sdk.shared import error as shared_error
from diverge_sdk.wire.decode import DecodeError, split_tag
from diverge_sdk.wire.encode import tagged

__all__ = ["Frame", "FRAME", "ErrorVariant", "encode", "decode"]


class ErrorVariant(Strict):
    """A failure. Tag `6`.

    Nothing changed. See `shared.error.Error` for why it says so little."""

    error: shared_error.Error


Frame = Literal["edited"] | Literal["not_found"] | Literal["insufficient_capacity"] | Literal["content_too_large"] | Literal["held"] | Literal["forbidden"] | Literal["provided"] | ErrorVariant
"""An edit's answer: the volume is as the request states, no volume is
the one named, the provider has no room, the volume holds more than
that, the volume is held, forbidden, or a failure.

An edit is one question and one reply, so there is exactly one of
these per scope, before the finish that ends it. A payload leads with
one byte saying which — `0` for `Edited`, `1` for `NotFound`, `2` for
`InsufficientCapacity`, `3` for `ContentTooLarge`, `4` for `Held`, `5`
for `Forbidden`, `6` for `Error` — and only the error carries anything
after it.

# Answers, and one failure

`NotFound`, `InsufficientCapacity`, `ContentTooLarge` and `Held` are
ANSWERS: the civilization looked, and no volume is the one named, or the
provider cannot reserve that many bytes, or the volume holds more than
the size asked for, or a running container has it or a download, an
upload or a transfer is on it, and in each case nothing changed and
nothing is retried — a size to ask smaller, a volume to empty first, a
volume to ask about again once it is free. An `Error` is the absence
of an answer: the civilization could not ask, or the provider answered an
error, in whichever's words, and the volume is as it was. The request
is applied whole or not at all.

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

EDITED = 0
NOT_FOUND = 1
INSUFFICIENT_CAPACITY = 2
CONTENT_TOO_LARGE = 3
HELD = 4
FORBIDDEN = 5
ERROR = 6
PROVIDED = 7


def encode(frame: Frame) -> bytes:
    """A tag, then the variant's own JSON, if it has any."""
    if isinstance(frame, ErrorVariant):
        return tagged(ERROR, shared_error.encode(frame.error))
    if frame == "edited":
        return tagged(EDITED)
    if frame == "not_found":
        return tagged(NOT_FOUND)
    if frame == "insufficient_capacity":
        return tagged(INSUFFICIENT_CAPACITY)
    if frame == "content_too_large":
        return tagged(CONTENT_TOO_LARGE)
    if frame == "held":
        return tagged(HELD)
    if frame == "forbidden":
        return tagged(FORBIDDEN)
    return tagged(PROVIDED)


def decode(data: bytes) -> Frame:
    """A frame out of its payload: the tag, then the variant's own JSON,
    parsed as what the tag promised."""
    tag, rest = split_tag(data)
    if tag == EDITED:
        return "edited"
    if tag == NOT_FOUND:
        return "not_found"
    if tag == INSUFFICIENT_CAPACITY:
        return "insufficient_capacity"
    if tag == CONTENT_TOO_LARGE:
        return "content_too_large"
    if tag == HELD:
        return "held"
    if tag == FORBIDDEN:
        return "forbidden"
    if tag == PROVIDED:
        return "provided"
    if tag == ERROR:
        return ErrorVariant(error=shared_error.decode(rest))
    raise DecodeError("unexpected_tag", tag)
