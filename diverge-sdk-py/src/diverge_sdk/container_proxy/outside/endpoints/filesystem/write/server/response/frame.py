"""What a server's response frame carries for a write."""

from __future__ import annotations

from typing import Literal

from pydantic import TypeAdapter

from diverge_sdk._model import Strict
from diverge_sdk.shared import error as shared_error
from diverge_sdk.wire.decode import DecodeError, split_tag
from diverge_sdk.wire.encode import tagged

__all__ = ["Frame", "FRAME", "ErrorVariant", "encode", "decode"]


class ErrorVariant(Strict):
    """A failure. Tag `1`: a missing parent, a destination that cannot be
    replaced, content that ended in an error. See `shared.error.Error`
    for why it says so little."""

    error: shared_error.Error


Frame = Literal["written"] | ErrorVariant
"""The file landed, or it did not. A payload leads with one byte saying
which (`0` `"written"`, `1` `ErrorVariant`) and the rest is that
variant's own bytes: nothing for `"written"`, which is a
`shared.containers.write_path` response frame and means the same thing
wherever the exchange happens; the error's JSON for the error, the
exchange's own.

| the scope ends with | means |
|---------------------|-------|
| a `"written"`, then a finish | the file is at the path |
| an error, then a finish | it is not, and nothing partial is |

Only a finish ends it, and it comes only once the content channel has:
the proxy answers when it knows."""

FRAME: TypeAdapter[Frame] = TypeAdapter(Frame)

_WRITTEN = 0
_ERROR = 1


def encode(frame: Frame) -> bytes:
    """The tag, and for the error its JSON."""
    if isinstance(frame, ErrorVariant):
        return tagged(_ERROR, shared_error.encode(frame.error))
    return tagged(_WRITTEN)


def decode(data: bytes) -> Frame:
    """A frame out of its payload."""
    tag, rest = split_tag(data)
    if tag == _WRITTEN:
        return "written"
    if tag == _ERROR:
        return ErrorVariant(error=shared_error.decode(rest))
    raise DecodeError("unexpected_tag", tag)
