"""What a server's response frame carries for a connect."""

from __future__ import annotations

from typing import Literal

from pydantic import TypeAdapter

from diverge_sdk._model import Strict
from diverge_sdk.shared import error as shared_error
from diverge_sdk.wire.decode import DecodeError, split_tag
from diverge_sdk.wire.encode import tagged

__all__ = ["Frame", "FRAME", "ErrorVariant", "FrameVariant", "encode", "decode"]


class ErrorVariant(Strict):
    """The connection did not open: a daemon not accepting here, one that
    declined, or the provider's own failure. Tag `1`, then the error as
    JSON; the finish follows."""

    error: shared_error.Error


class FrameVariant(Strict):
    """One server frame of the relayed connection, the acceptor's, after
    `connected`. Tag `2`, then the frame's bytes as they are, unread: the
    first the acceptor's token, the rest sealed."""

    frame: bytes


Frame = Literal["connected"] | ErrorVariant | FrameVariant | Literal["unsupported"]
"""A connect's responses. First exactly one of: `connected` (tag `0`),
the connection open; the error; or `unsupported` (tag `3`), a provider
that relays no daemon connections (no `connections` capability), sent
first and alone. After `connected`, every response is a `frame`, until
the acceptor hangs up, which is the finish."""

FRAME: TypeAdapter[Frame] = TypeAdapter(Frame)

CONNECTED = 0
ERROR = 1
FRAME_TAG = 2
UNSUPPORTED = 3


def encode(frame: Frame) -> bytes:
    """A tag, then the error's JSON or the frame's bytes, if any."""
    if isinstance(frame, ErrorVariant):
        return tagged(ERROR, shared_error.encode(frame.error))
    if isinstance(frame, FrameVariant):
        return tagged(FRAME_TAG, frame.frame)
    return tagged(CONNECTED if frame == "connected" else UNSUPPORTED)


def decode(data: bytes) -> Frame:
    """A frame out of its payload: the tag, then what it promised."""
    tag, rest = split_tag(data)
    if tag == CONNECTED:
        return "connected"
    if tag == ERROR:
        return ErrorVariant(error=shared_error.decode(rest))
    if tag == FRAME_TAG:
        return FrameVariant(frame=rest)
    if tag == UNSUPPORTED:
        return "unsupported"
    raise DecodeError("unexpected_tag", tag)
