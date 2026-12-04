"""Present, missing, or error."""

from __future__ import annotations

from typing import Literal

from pydantic import TypeAdapter

from diverge_sdk._model import Strict

from ..._utf8 import text
from ...error import ResponseError
from ..stat import Stat, decode_stat, encode_stat

__all__ = ["Frame", "FRAME", "Present", "ErrorVariant", "encode", "decode"]


class Present(Strict):
    """Kind `0`. What the entry is, how long, whose, and when: a `Stat`."""

    present: Stat


class ErrorVariant(Strict):
    """Kind `2`. The stat was refused or failed, and this says why, for a
    reader rather than a program."""

    error: str


Frame = Present | Literal["missing"] | ErrorVariant
"""The one message that answers a stat: `[kind: u8][stat... |
message...]`. `"missing"`, kind `1`: there is nothing at the path; on a
file mount, the caller holds nothing under the id yet, and the file
reads as empty (the same absence `read` reports)."""

FRAME: TypeAdapter[Present | Literal["missing"] | ErrorVariant] = TypeAdapter(Frame)


def encode(frame: Present | Literal["missing"] | ErrorVariant) -> bytes:
    """A kind byte, then the stat or the message."""
    if isinstance(frame, Present):
        return b"\x00" + encode_stat(frame.present)
    if isinstance(frame, ErrorVariant):
        return b"\x02" + frame.error.encode("utf-8")
    return b"\x01"


def decode(data: bytes) -> Present | Literal["missing"] | ErrorVariant:
    """The one message."""
    if not data:
        raise ResponseError("empty")
    kind = data[0]
    if kind == 0:
        return Present(present=decode_stat(data[1:])[0])
    if kind == 1:
        return "missing"
    if kind == 2:
        return ErrorVariant(error=text(data[1:], ResponseError("message_utf8")))
    raise ResponseError("unknown_kind", kind)
