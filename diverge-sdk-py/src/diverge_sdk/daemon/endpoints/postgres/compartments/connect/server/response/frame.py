"""What a server's response frame carries for a connect."""

from __future__ import annotations

from typing import Literal

from pydantic import TypeAdapter

from diverge_sdk._model import Strict
from diverge_sdk.shared import error as shared_error
from diverge_sdk.wire.decode import DecodeError, split_tag
from diverge_sdk.wire.encode import tagged

__all__ = ["Frame", "FRAME", "ErrorVariant", "encode", "decode"]


class ErrorVariant(Strict):
    """A failure before anything was dialled. Tag `3`."""

    error: shared_error.Error


Frame = Literal["bytes"] | Literal["not_found"] | Literal["forbidden"] | ErrorVariant
"""One answer on a connection: bytes the database said, or the one answer
that says why there is no connection.

A payload leads with one byte saying which — `0` for `Bytes`, `1` for
`NotFound`, `2` for `Forbidden`, `3` for `Error`. The rules:

1. `Bytes` comes zero or more times, in the order the database said
   them, and the finish follows the last: the session over, by either
   end. Where they are cut means nothing.
2. `NotFound`, `Forbidden` and `Error` each come alone, with nothing
   before them, and the finish follows: no connection was made.
3. What fails once the connection is admitted is in the bytes, as
   Postgres's own `ErrorResponse`: see `connect`.

# As JSON

For a client that prints what the daemon answered: the variant, snake
case, over its payload — the bytes in base64, `{"bytes":"…"}`,
`{"error":…}` — and a bare variant the string alone — `"not_found"`.
The wire is the tag byte and the payload, never this."""

FRAME: TypeAdapter[Frame] = TypeAdapter(Frame)

BYTES = 0
NOT_FOUND = 1
FORBIDDEN = 2
ERROR = 3


def encode(frame: Frame) -> bytes:
    """A tag, then the variant's own JSON, if it has any."""
    if isinstance(frame, ErrorVariant):
        return tagged(ERROR, shared_error.encode(frame.error))
    if frame == "bytes":
        return tagged(BYTES)
    if frame == "not_found":
        return tagged(NOT_FOUND)
    return tagged(FORBIDDEN)


def decode(data: bytes) -> Frame:
    """A frame out of its payload: the tag, then the variant's own JSON,
    parsed as what the tag promised."""
    tag, rest = split_tag(data)
    if tag == BYTES:
        return "bytes"
    if tag == NOT_FOUND:
        return "not_found"
    if tag == FORBIDDEN:
        return "forbidden"
    if tag == ERROR:
        return ErrorVariant(error=shared_error.decode(rest))
    raise DecodeError("unexpected_tag", tag)
