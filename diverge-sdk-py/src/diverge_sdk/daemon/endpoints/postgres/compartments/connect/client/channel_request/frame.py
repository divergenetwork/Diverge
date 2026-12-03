"""The channels a client opens on a connection.

The rules:

1. `Close` ends the session: it is the scope's cancel (see `cancel`),
   which the daemon answers with the channel's bare finish, and then
   the scope's.
2. `Bytes` is answered by the channel's finish, and nothing before it,
   once the daemon has taken the bytes toward the database. A client
   sends its next `Bytes` once the last is finished, which is what
   keeps them in order; where the bytes are cut is the client's to
   choose, and means nothing.
3. A channel opened after the session ended is answered by its finish
   and does nothing."""

from __future__ import annotations

from typing import Literal

from pydantic import TypeAdapter

from diverge_sdk._model import Strict
from diverge_sdk.wire.decode import DecodeError, parse, split_tag
from diverge_sdk.wire.encode import json, tagged

__all__ = ["Frame", "FRAME", "Bytes", "encode", "decode"]


class Bytes(Strict):
    """Tag `1`: these bytes of the frontend protocol, for the database."""

    bytes: &'a [u8]


Frame = Literal["close"] | Bytes
"""One channel on a connection: one byte of tag, then nothing for
`Close`, and the bytes as they are for `Bytes`."""

FRAME: TypeAdapter[Frame] = TypeAdapter(Frame)

_BYTES: TypeAdapter[&'a [u8]] = TypeAdapter(&'a [u8])

CLOSE = 0
BYTES = 1


def encode(frame: Frame) -> bytes:
    """A tag, then the variant's own JSON, if it has any."""
    if isinstance(frame, Bytes):
        return tagged(BYTES, json(frame.bytes, _BYTES))
    return tagged(CLOSE)


def decode(data: bytes) -> Frame:
    """A frame out of its payload: the tag, then the variant's own JSON,
    parsed as what the tag promised."""
    tag, rest = split_tag(data)
    if tag == CLOSE:
        return "close"
    if tag == BYTES:
        return Bytes(bytes=parse(_BYTES, rest))
    raise DecodeError("unexpected_tag", tag)
