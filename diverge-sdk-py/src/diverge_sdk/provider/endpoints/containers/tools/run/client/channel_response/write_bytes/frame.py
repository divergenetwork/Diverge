"""What a client's response frame carries on a write content channel."""

from __future__ import annotations

from pydantic import TypeAdapter

from diverge_sdk._model import Strict
from diverge_sdk.shared import error as shared_error
from diverge_sdk.shared.containers.write_bytes.response import frame as write_bytes
from diverge_sdk.wire.decode import DecodeError, split_tag
from diverge_sdk.wire.encode import tagged

__all__ = ["Frame", "FRAME", "Body", "ErrorVariant", "encode", "decode"]


class Body(Strict):
    """A piece of the file. Tag `0`: what a piece of a file is anywhere,
    `shared.containers.write_bytes.response.Frame`."""

    body: write_bytes.Frame


class ErrorVariant(Strict):
    """A failure. Tag `1`.

    The caller cannot supply the content it was asked for: the source
    went away, the read it was piping stopped, whatever it knows. See
    `shared.error.Error` for why it says so little."""

    error: shared_error.Error


Frame = Body | ErrorVariant
"""A piece of the file being written, or the news that there will not
be one.

A payload leads with one byte saying which (`0` for `Body`, `1` for
`ErrorVariant`) and the rest is that variant's own bytes: the piece
verbatim, or the error's JSON.

| the channel ends with | means |
|-----------------------|-------|
| bodies, then a finish | that was the whole content |
| an error, then a finish | the full content was not streamed |

Only a finish ends it. What a provider does with a write that ended in
an error is not specified here. The failure is this scope's, the bytes
are not: the body is what a piece of a file is anywhere, and the error
beside it is the exchange's own."""

FRAME: TypeAdapter[Frame] = TypeAdapter(Frame)

_BODY = 0
_ERROR = 1


def encode(frame: Frame) -> bytes:
    """The tag, then the piece verbatim or the error's JSON."""
    if isinstance(frame, Body):
        return tagged(_BODY, write_bytes.encode(frame.body))
    return tagged(_ERROR, shared_error.encode(frame.error))


def decode(data: bytes) -> Frame:
    """The frame out of its payload: an empty one, a tag that is
    neither, or an error that does not parse is the `DecodeError`."""
    tag, rest = split_tag(data)
    if tag == _BODY:
        return Body(body=write_bytes.decode(rest))
    if tag == _ERROR:
        return ErrorVariant(error=shared_error.decode(rest))
    raise DecodeError("unexpected_tag", tag)
