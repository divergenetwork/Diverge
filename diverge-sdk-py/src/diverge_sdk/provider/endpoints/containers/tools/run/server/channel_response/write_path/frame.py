"""What a server's channel response frame carries on a write channel."""

from __future__ import annotations

from pydantic import TypeAdapter

from diverge_sdk._model import Strict
from diverge_sdk.shared import error as shared_error
from diverge_sdk.shared.containers.write_path.response import frame as write_path
from diverge_sdk.wire.decode import DecodeError, split_tag
from diverge_sdk.wire.encode import tagged

__all__ = ["Frame", "FRAME", "Written", "ErrorVariant", "encode", "decode"]


class Written(Strict):
    """The file is at the path. Tag `0`: `shared.containers.write_path.response.Frame`,
    which carries nothing."""

    written: write_path.Frame = None


class ErrorVariant(Strict):
    """A failure. Tag `1`. See `shared.error.Error` for why it says so
    little."""

    error: shared_error.Error


Frame = Written | ErrorVariant
"""The file landed, or it did not.

A payload leads with one byte saying which (`0` for `Written`, `1` for
`ErrorVariant`) and the rest is that variant's own bytes.

| the channel ends with | means |
|-----------------------|-------|
| a written, then a finish | the file is at the path |
| an error, then a finish | it is not, and nothing partial is |

Only a finish ends it. The failure is this scope's, the answer is
not."""

FRAME: TypeAdapter[Frame] = TypeAdapter(Frame)

_WRITTEN = 0
_ERROR = 1


def encode(frame: Frame) -> bytes:
    """The tag, then nothing, or the error's JSON."""
    if isinstance(frame, Written):
        return tagged(_WRITTEN, write_path.encode(frame.written))
    return tagged(_ERROR, shared_error.encode(frame.error))


def decode(data: bytes) -> Frame:
    """The frame out of its payload: an empty one, a tag that is
    neither, or an error that does not parse is the `DecodeError`."""
    tag, rest = split_tag(data)
    if tag == _WRITTEN:
        return Written(written=write_path.decode(rest))
    if tag == _ERROR:
        return ErrorVariant(error=shared_error.decode(rest))
    raise DecodeError("unexpected_tag", tag)
