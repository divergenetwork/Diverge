"""Present, missing, or error."""

from __future__ import annotations

from typing import Literal

from pydantic import TypeAdapter

from diverge_sdk._model import Strict

from ..._utf8 import text
from ...error import ResponseError

__all__ = ["Frame", "FRAME", "Present", "ErrorVariant", "encode", "decode"]


class Present(Strict):
    """Kind `0`. The piece's bytes, verbatim: at most the length asked,
    fewer at the end of the file, and none at or past it."""

    present: bytes


class ErrorVariant(Strict):
    """Kind `2`. The read was refused or failed, and this says why, for a
    reader rather than a program: what a caller can refuse is its
    policy and not this specification's."""

    error: str


Frame = Present | Literal["missing"] | ErrorVariant
"""The one message that answers a read: `[kind: u8][bytes... |
message...]`. `"missing"`, kind `1`: the caller holds nothing at the
path; on a file mount, nothing under the id yet, and the file reads as
empty until the first write makes it."""

FRAME: TypeAdapter[Present | Literal["missing"] | ErrorVariant] = TypeAdapter(Frame)


def encode(frame: Present | Literal["missing"] | ErrorVariant) -> bytes:
    """A kind byte, then the bytes or the message."""
    if isinstance(frame, Present):
        return b"\x00" + frame.present
    if isinstance(frame, ErrorVariant):
        return b"\x02" + frame.error.encode("utf-8")
    return b"\x01"


def decode(data: bytes) -> Present | Literal["missing"] | ErrorVariant:
    """The one message."""
    if not data:
        raise ResponseError("empty")
    kind = data[0]
    if kind == 0:
        return Present(present=data[1:])
    if kind == 1:
        return "missing"
    if kind == 2:
        return ErrorVariant(error=text(data[1:], ResponseError("message_utf8")))
    raise ResponseError("unknown_kind", kind)
