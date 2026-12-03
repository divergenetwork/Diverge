"""What a server's channel response frame carries on a transfer channel."""

from __future__ import annotations

from pydantic import TypeAdapter

from diverge_sdk._model import Strict
from diverge_sdk.shared import error as shared_error
from diverge_sdk.shared.containers.transfer.response import frame as transfer
from diverge_sdk.wire.decode import DecodeError, split_tag
from diverge_sdk.wire.encode import tagged

__all__ = ["Frame", "FRAME", "Transferred", "ErrorVariant", "encode", "decode"]


class Transferred(Strict):
    """The file is at the destination. Tag `0`: `shared.containers.transfer.response.Frame`,
    which carries nothing."""

    transferred: transfer.Frame = None


class ErrorVariant(Strict):
    """A failure. Tag `1`. See `shared.error.Error` for why it says so
    little."""

    error: shared_error.Error


Frame = Transferred | ErrorVariant
"""The file landed in the other container, or it did not.

A payload leads with one byte saying which (`0` for `Transferred`, `1` for
`ErrorVariant`) and the rest is that variant's own bytes.

| the channel ends with | means |
|-----------------------|-------|
| a transferred, then a finish | the file is at the destination |
| an error, then a finish | it is not, and nothing partial is |

Only a finish ends it. The failure is this scope's, the answer is
not."""

FRAME: TypeAdapter[Frame] = TypeAdapter(Frame)

_TRANSFERRED = 0
_ERROR = 1


def encode(frame: Frame) -> bytes:
    """The tag, then nothing, or the error's JSON."""
    if isinstance(frame, Transferred):
        return tagged(_TRANSFERRED, transfer.encode(frame.transferred))
    return tagged(_ERROR, shared_error.encode(frame.error))


def decode(data: bytes) -> Frame:
    """The frame out of its payload: an empty one, a tag that is
    neither, or an error that does not parse is the `DecodeError`."""
    tag, rest = split_tag(data)
    if tag == _TRANSFERRED:
        return Transferred(transferred=transfer.decode(rest))
    if tag == _ERROR:
        return ErrorVariant(error=shared_error.decode(rest))
    raise DecodeError("unexpected_tag", tag)
