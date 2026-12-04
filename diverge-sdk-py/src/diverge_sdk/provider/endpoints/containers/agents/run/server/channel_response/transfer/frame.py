"""What a server's channel response frame carries on a transfer channel."""

from __future__ import annotations

from pydantic import TypeAdapter

from diverge_sdk._model import Strict
from diverge_sdk.shared import error as shared_error
from diverge_sdk.wire.decode import DecodeError, split_tag
from diverge_sdk.wire.encode import tagged

__all__ = ["Frame", "FRAME", "Transferred", "ErrorVariant", "encode", "decode"]


class Transferred(Strict):
    """The file is at the destination. Tag `0`.

    It carries `shared.containers.transfer.response.Frame`, which
    is nothing: `null` as JSON, no bytes on the wire."""

    transferred: None = None


class ErrorVariant(Strict):
    """A failure. Tag `1`. See `shared.error.Error` for why it says so
    little."""

    error: shared_error.Error


Frame = Transferred | ErrorVariant
"""The file landed in the other container, or it did not.

A payload leads with one byte saying which (`0` for `Transferred`, `1` for
`ErrorVariant`) and the rest is that variant's own bytes: nothing, or
the error's JSON.

| the channel ends with | means |
|-----------------------|-------|
| a `transferred`, then a finish | the file is at the destination |
| an error, then a finish | it is not, and nothing partial is |

Only a finish ends it. What a caller does about an error is not
specified here. `Transferred` carries
`shared.containers.transfer.response.Frame`, which means the same thing
wherever the exchange happens; the error beside it is the exchange's
own."""

FRAME: TypeAdapter[Frame] = TypeAdapter(Frame)

_TRANSFERRED = 0
_ERROR = 1


def encode(frame: Frame) -> bytes:
    """The tag alone, or the tag and the error's JSON."""
    if isinstance(frame, Transferred):
        return tagged(_TRANSFERRED)
    return tagged(_ERROR, shared_error.encode(frame.error))


def decode(data: bytes) -> Frame:
    """The frame out of its payload; a tag that names neither is the
    `unexpected_tag` error. What follows `transferred`'s tag is ignored, as
    the shared frame ignores it."""
    tag, rest = split_tag(data)
    if tag == _TRANSFERRED:
        return Transferred()
    if tag == _ERROR:
        return ErrorVariant(error=shared_error.decode(rest))
    raise DecodeError("unexpected_tag", tag)
