"""What a server's response frame carries for a create."""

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


Frame = Literal["created"] | Literal["no_provider"] | Literal["exists"] | Literal["insufficient_capacity"] | Literal["unsupported"] | Literal["forbidden"] | ErrorVariant
"""A create's answer: the volume exists, no provider is the one named,
the name is taken, the provider has no room, the provider keeps no
such volume, forbidden, or a failure.

A create is one question and one reply, so there is exactly one of
these per scope, before the finish that ends it. A payload leads with
one byte saying which — `0` for `Created`, `1` for `NoProvider`, `2`
for `Exists`, `3` for `InsufficientCapacity`, `4` for `Unsupported`,
`5` for `Forbidden`, `6` for `Error` — and only the error carries
anything after it.

# Answers, and one failure

`NoProvider`, `Exists`, `InsufficientCapacity` and `Unsupported` are
ANSWERS: the civilization looked, and no provider is the one named, or the
name is a volume's on that provider already, or the provider cannot
reserve that many bytes, or the provider's capabilities keep no volume
at all or none of the mode asked — which the civilization knows from the
provider's `info` and asks no further — and in each case nothing
exists and nothing is retried: a size the provider has no room for is
one to ask smaller, a mode it does not keep one to ask another
provider for. An `Error` is the absence of an answer: the civilization could
not ask, or the provider answered an error, in whichever's words, and
nothing partial exists.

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

CREATED = 0
NO_PROVIDER = 1
EXISTS = 2
INSUFFICIENT_CAPACITY = 3
UNSUPPORTED = 4
FORBIDDEN = 5
ERROR = 6


def encode(frame: Frame) -> bytes:
    """A tag, then the variant's own JSON, if it has any."""
    if isinstance(frame, ErrorVariant):
        return tagged(ERROR, shared_error.encode(frame.error))
    if frame == "created":
        return tagged(CREATED)
    if frame == "no_provider":
        return tagged(NO_PROVIDER)
    if frame == "exists":
        return tagged(EXISTS)
    if frame == "insufficient_capacity":
        return tagged(INSUFFICIENT_CAPACITY)
    if frame == "unsupported":
        return tagged(UNSUPPORTED)
    return tagged(FORBIDDEN)


def decode(data: bytes) -> Frame:
    """A frame out of its payload: the tag, then the variant's own JSON,
    parsed as what the tag promised."""
    tag, rest = split_tag(data)
    if tag == CREATED:
        return "created"
    if tag == NO_PROVIDER:
        return "no_provider"
    if tag == EXISTS:
        return "exists"
    if tag == INSUFFICIENT_CAPACITY:
        return "insufficient_capacity"
    if tag == UNSUPPORTED:
        return "unsupported"
    if tag == FORBIDDEN:
        return "forbidden"
    if tag == ERROR:
        return ErrorVariant(error=shared_error.decode(rest))
    raise DecodeError("unexpected_tag", tag)
