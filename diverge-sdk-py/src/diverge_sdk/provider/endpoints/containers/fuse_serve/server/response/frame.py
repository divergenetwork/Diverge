"""What a server's response frame carries for a container FUSE serve."""

from __future__ import annotations

from typing import Literal

from pydantic import TypeAdapter

from diverge_sdk._model import Strict
from diverge_sdk.shared import error as shared_error
from diverge_sdk.wire.decode import DecodeError, split_tag
from diverge_sdk.wire.encode import tagged

__all__ = ["Frame", "FRAME", "ErrorVariant", "SERVING", "ERROR", "encode", "decode"]


class ErrorVariant(Strict):
    """A failure. Tag `1`.

    `{"kind":"missing"}` for an id under which no container of the
    caller's runs (whether somebody else's does is not said) and
    otherwise the proxy's own words for the path. See
    `shared.error.Error` for why it says so little."""

    error: shared_error.Error


Frame = Literal["serving"] | ErrorVariant
"""The subtree is served, or the news that it will not be.

A payload leads with one byte saying which (`0` for `"serving"`, `1` for
`ErrorVariant`) and the rest is that variant's own JSON, of which only
the error has any. `"serving"`: the proxy serves the subtree, and asks
may be opened.

| the scope | means |
|-----------|-------|
| a serving, then quiet, and stays open | the proxy serves the subtree, and every ask the caller opens is answered on its channel |
| a serving, then a finish | the caller cancelled, or the container ended |
| an error, then a finish | it was not served: no container of the caller's runs under the id, the path is not a directory of it, or the proxy refused |

Exactly one response, first. Nothing else comes on channel `0`; the
answers to asks come on the asks' channels."""

FRAME: TypeAdapter[Frame] = TypeAdapter(Frame)

SERVING = 0
"""Tag for `"serving"`."""

ERROR = 1
"""Tag for `ErrorVariant`."""


def encode(frame: Frame) -> bytes:
    """A tag, then the error's JSON where it is one."""
    if isinstance(frame, ErrorVariant):
        return tagged(ERROR, shared_error.encode(frame.error))
    return tagged(SERVING)


def decode(data: bytes) -> Frame:
    """A frame out of its payload: the tag, then the error's JSON where
    the tag says error."""
    tag, rest = split_tag(data)
    if tag == SERVING:
        return "serving"
    if tag == ERROR:
        return ErrorVariant(error=shared_error.decode(rest))
    raise DecodeError("unexpected_tag", tag)
