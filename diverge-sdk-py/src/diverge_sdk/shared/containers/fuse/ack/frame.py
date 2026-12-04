"""Ok, or why not."""

from __future__ import annotations

from typing import Literal

from pydantic import TypeAdapter

from diverge_sdk._model import Strict

from .._utf8 import text
from ..error import ResponseError

__all__ = ["Frame", "FRAME", "ErrorVariant", "encode", "decode"]


class ErrorVariant(Strict):
    """Kind `1`. It did not, and this says why, for a reader rather than
    a program: what a caller can refuse (a mount it keeps unchangeable,
    a directory it will not empty, a path it will not serve) is its
    policy and not this specification's."""

    error: str


Frame = Literal["ok"] | ErrorVariant | Literal["read_only"]
"""The one message that answers a mutation: `[kind: u8][message...]`.

`"ok"`, kind `0`: it happened, the caller holds the result.
`ErrorVariant`, kind `1`: it did not, and why. `"read_only"`, kind `2`:
it did not, because the volume behind the mount is read only, and no
change is made to it; nothing after the kind. The program sees a
read-only filesystem, `EROFS`, and every immutable ask on the same
mount goes through."""

FRAME: TypeAdapter[Literal["ok", "read_only"] | ErrorVariant] = TypeAdapter(Frame)


def encode(frame: Literal["ok", "read_only"] | ErrorVariant) -> bytes:
    """A kind byte, and the message for an error."""
    if isinstance(frame, ErrorVariant):
        return b"\x01" + frame.error.encode("utf-8")
    return b"\x00" if frame == "ok" else b"\x02"


def decode(data: bytes) -> Literal["ok", "read_only"] | ErrorVariant:
    """The one message."""
    if not data:
        raise ResponseError("empty")
    kind = data[0]
    if kind == 0:
        return "ok"
    if kind == 1:
        return ErrorVariant(error=text(data[1:], ResponseError("message_utf8")))
    if kind == 2:
        return "read_only"
    raise ResponseError("unknown_kind", kind)
