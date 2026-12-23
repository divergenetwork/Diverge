"""What a server's response frame carries for an upload."""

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


Frame = Literal["uploaded"] | Literal["not_found"] | Literal["held"] | Literal["forbidden"] | ErrorVariant
"""An upload's answer: the files are in place, no volume is the one
named, the volume is held, forbidden, or a failure.

An upload is one question and one reply, sent once every content
channel has finished, so there is exactly one of these per scope,
before the finish that ends it. A payload leads with one byte saying
which — `0` for `Uploaded`, `1` for `NotFound`, `2` for `Held`, `3`
for `Forbidden`, `4` for `Error` — and only the error carries anything
after it.

# Answers, and one failure

`NotFound` and `Held` are ANSWERS: the civilization looked, and no volume is
the one named, or a running container has it or another download,
upload or transfer is on it, and in either case nothing was asked for
and nothing landed. An `Error` is the absence of an answer: a content
channel ended in an error, a path was never finished, the provider
could not take the file, whatever the civilization knows; a file is at its
path whole or as it was, never the half between, and files that landed
before the failure stay.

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

UPLOADED = 0
NOT_FOUND = 1
HELD = 2
FORBIDDEN = 3
ERROR = 4


def encode(frame: Frame) -> bytes:
    """A tag, then the variant's own JSON, if it has any."""
    if isinstance(frame, ErrorVariant):
        return tagged(ERROR, shared_error.encode(frame.error))
    if frame == "uploaded":
        return tagged(UPLOADED)
    if frame == "not_found":
        return tagged(NOT_FOUND)
    if frame == "held":
        return tagged(HELD)
    return tagged(FORBIDDEN)


def decode(data: bytes) -> Frame:
    """A frame out of its payload: the tag, then the variant's own JSON,
    parsed as what the tag promised."""
    tag, rest = split_tag(data)
    if tag == UPLOADED:
        return "uploaded"
    if tag == NOT_FOUND:
        return "not_found"
    if tag == HELD:
        return "held"
    if tag == FORBIDDEN:
        return "forbidden"
    if tag == ERROR:
        return ErrorVariant(error=shared_error.decode(rest))
    raise DecodeError("unexpected_tag", tag)
