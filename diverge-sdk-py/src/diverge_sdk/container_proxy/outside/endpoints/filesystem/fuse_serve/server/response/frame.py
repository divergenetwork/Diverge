"""What a server's response frame carries for a FUSE serve."""

from __future__ import annotations

from typing import Literal

from pydantic import TypeAdapter

from diverge_sdk._model import Strict
from diverge_sdk.shared import error as shared_error
from diverge_sdk.wire.decode import DecodeError, split_tag
from diverge_sdk.wire.encode import tagged

__all__ = ["Frame", "FRAME", "ErrorVariant", "encode", "decode"]


class ErrorVariant(Strict):
    """A failure. Tag `1`. See `shared.error.Error` for why it says so
    little."""

    error: shared_error.Error


Frame = Literal["serving"] | ErrorVariant
"""The subtree is served, or the news that it will not be. A payload
leads with one byte saying which (`0` `"serving"`, `1` `ErrorVariant`)
and the rest is that variant's own bytes, of which `"serving"` has none.

| the scope | means |
|-----------|-------|
| a serving, then quiet, and stays open | the subtree is served, and every ask the server opens is answered on its channel |
| a serving, then a finish | the server cancelled |
| an error, then a finish | it was not served: the path is not a directory of the container, or is one the proxy leaves out |

Exactly one response, first. Nothing else comes on channel `0`; the
answers to asks come on the asks' channels."""

FRAME: TypeAdapter[Frame] = TypeAdapter(Frame)

_SERVING = 0
_ERROR = 1


def encode(frame: Frame) -> bytes:
    """The tag, and for the error its JSON."""
    if isinstance(frame, ErrorVariant):
        return tagged(_ERROR, shared_error.encode(frame.error))
    return tagged(_SERVING)


def decode(data: bytes) -> Frame:
    """A frame out of its payload."""
    tag, rest = split_tag(data)
    if tag == _SERVING:
        return "serving"
    if tag == _ERROR:
        return ErrorVariant(error=shared_error.decode(rest))
    raise DecodeError("unexpected_tag", tag)
