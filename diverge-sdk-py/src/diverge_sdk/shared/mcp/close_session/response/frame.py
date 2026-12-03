"""What closing a session produced."""

from __future__ import annotations

from typing import Annotated, Literal

from mcp_types import ErrorData
from pydantic import PlainSerializer, TypeAdapter

from diverge_sdk._model import Strict
from diverge_sdk.wire.decode import DecodeError, parse, split_tag
from diverge_sdk.wire.encode import tagged

from ..._json import dump, plain

__all__ = ["Frame", "FRAME", "ErrorVariant", "encode", "decode"]


class ErrorVariant(Strict):
    """It could not be closed. Tag `1`. MCP's `ErrorData`, for the
    reason the other MCP exchanges give: what is relayed is the MCP
    side's failure, not the provider's."""

    error: Annotated[ErrorData, PlainSerializer(plain)]


Frame = Literal["closed"] | ErrorVariant
"""The session is closed, or the reason it could not be. A payload
leads with one byte saying which (`0` for `"closed"`, `1` for the
error) and the rest is that variant's own bytes. The rules:

1. `"closed"` is the tag alone: nothing follows it. The session is
   closed, or was never open.
2. The error is the tag and then the `ErrorData`'s JSON, as every
   other MCP exchange's error is.
3. One frame answers the channel, then the finish."""

FRAME: TypeAdapter[Frame] = TypeAdapter(Frame)

CLOSED = 0
"""Tag for `"closed"`."""
ERROR = 1
"""Tag for the error."""


def encode(frame: Frame) -> bytes:
    """The tag, and the error's JSON after it where there is one."""
    if isinstance(frame, ErrorVariant):
        return tagged(ERROR, dump(frame.error))
    return tagged(CLOSED)


def decode(data: bytes) -> Frame:
    """A frame out of its payload. Rule 1: whatever follows `"closed"`'s
    tag is ignored, as an empty request ignores its bytes."""
    tag, rest = split_tag(data)
    if tag == CLOSED:
        return "closed"
    if tag == ERROR:
        return ErrorVariant(error=parse(ErrorData, rest))
    raise DecodeError("unexpected_tag", tag)
