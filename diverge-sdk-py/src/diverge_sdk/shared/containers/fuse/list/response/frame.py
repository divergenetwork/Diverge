"""The entries, missing, or error."""

from __future__ import annotations

import struct
from typing import Literal

from pydantic import TypeAdapter

from diverge_sdk._model import Strict

from ..._utf8 import text
from ...entry import Entry, decode_entry, encode_entry
from ...error import ResponseError

__all__ = ["Frame", "FRAME", "Entries", "ErrorVariant", "encode", "decode"]

_COUNT = 4


class Entries(Strict):
    """Kind `0`. The directory's entries, each an `Entry`, in whatever
    order the caller keeps them. Empty is an empty directory."""

    entries: list[Entry]


class ErrorVariant(Strict):
    """Kind `2`. The listing was refused or failed, and this says why,
    for a reader rather than a program."""

    error: str


Frame = Entries | Literal["missing"] | ErrorVariant
"""The one message that answers a listing:
`[kind: u8][count: u32 BE][entry...]... | [kind: u8][message...]`.
`"missing"`, kind `1`: there is no such directory (the caller holds
nothing at the path, or a file there)."""

FRAME: TypeAdapter[Entries | Literal["missing"] | ErrorVariant] = TypeAdapter(Frame)


def encode(frame: Entries | Literal["missing"] | ErrorVariant) -> bytes:
    """A kind byte, then the count and the entries, or the message. A
    name longer than its prefix holds is `ResponseEncodeError`."""
    if isinstance(frame, Entries):
        return b"\x00" + struct.pack(">I", len(frame.entries)) + b"".join(encode_entry(entry) for entry in frame.entries)
    if isinstance(frame, ErrorVariant):
        return b"\x02" + frame.error.encode("utf-8")
    return b"\x01"


def decode(data: bytes) -> Entries | Literal["missing"] | ErrorVariant:
    """The one message."""
    if not data:
        raise ResponseError("empty")
    kind = data[0]
    if kind == 0:
        if len(data) < 1 + _COUNT:
            raise ResponseError("truncated")
        count = struct.unpack(">I", data[1 : 1 + _COUNT])[0]
        rest = data[1 + _COUNT :]
        entries: list[Entry] = []
        for _ in range(count):
            entry, rest = decode_entry(rest)
            entries.append(entry)
        return Entries(entries=entries)
    if kind == 1:
        return "missing"
    if kind == 2:
        return ErrorVariant(error=text(data[1:], ResponseError("message_utf8")))
    raise ResponseError("unknown_kind", kind)
