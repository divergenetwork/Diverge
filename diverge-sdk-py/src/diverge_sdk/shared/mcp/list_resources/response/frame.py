"""What resources a server offers."""

from __future__ import annotations

from typing import Annotated

from mcp_types import ErrorData, ListResourcesResult
from pydantic import PlainSerializer, TypeAdapter

from diverge_sdk._model import Strict
from diverge_sdk.wire.decode import DecodeError, parse, split_tag
from diverge_sdk.wire.encode import tagged

from ..._json import dump, plain

__all__ = ["Frame", "FRAME", "ResultVariant", "ErrorVariant", "encode", "decode"]


class ResultVariant(Strict):
    """    The resources, and the cursor for the rest if there are more. Tag `0`."""

    result: Annotated[ListResourcesResult, PlainSerializer(plain)]


class ErrorVariant(Strict):
    """The server refused or could not answer. Tag `1`. MCP's
    `ErrorData` rather than `shared.error.Error`: see `Frame`."""

    error: Annotated[ErrorData, PlainSerializer(plain)]


Frame = ResultVariant | ErrorVariant
"""The resources, or the reason there are none to give.

A payload leads with one byte saying which (`0` for the result, `1`
for the error) and the rest is that variant's own JSON. One frame,
then the finish. The error is MCP's `ErrorData`, relayed whole, for
the reason `call_tool` gives.

As JSON, `{"result":...}` or `{"error":...}`."""

FRAME: TypeAdapter[Frame] = TypeAdapter(Frame)

RESULT = 0
"""Tag for the result."""
ERROR = 1
"""Tag for the error."""


def encode(frame: Frame) -> bytes:
    """The tag, then the variant's own JSON, as rmcp writes it."""
    if isinstance(frame, ResultVariant):
        return tagged(RESULT, dump(frame.result))
    return tagged(ERROR, dump(frame.error))


def decode(data: bytes) -> Frame:
    """A frame out of its payload: the tag, then the variant's own JSON,
    parsed as MCP's type. A tag that names no variant is the
    `unexpected_tag` `DecodeError`."""
    tag, rest = split_tag(data)
    if tag == RESULT:
        return ResultVariant(result=parse(ListResourcesResult, rest))
    if tag == ERROR:
        return ErrorVariant(error=parse(ErrorData, rest))
    raise DecodeError("unexpected_tag", tag)
