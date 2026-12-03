"""One entry of a mounted directory, as a listing carries it."""

from __future__ import annotations

from typing import Literal

from diverge_sdk._model import Model

from . import prefixed
from ._utf8 import text
from .error import RequestError, ResponseEncodeError, ResponseError

__all__ = ["Kind", "Entry", "FILE", "DIRECTORY", "kind_byte", "kind_of", "encode_entry", "decode_entry"]

Kind = Literal["file", "directory"]
"""What an entry is (and, on a `mount` request, which kind of mount:
one file, or a tree): `"file"`, kind `0`, or `"directory"`, kind `1`.
One byte on the binary answers; the word where it rides JSON."""

FILE = 0
"""A file's byte."""
DIRECTORY = 1
"""A directory's byte."""


def kind_byte(kind: Kind) -> int:
    """The kind's byte."""
    return FILE if kind == "file" else DIRECTORY


def kind_of(byte: int) -> Kind:
    """The kind a byte is; any other byte is `ResponseError("unknown_kind")`."""
    if byte == FILE:
        return "file"
    if byte == DIRECTORY:
        return "directory"
    raise ResponseError("unknown_kind", byte)


class Entry(Model):
    """One entry of a directory, as a `list` answers it:
    `[kind: u8][name_len: u16 BE][name: utf8...]`.

    The name is the entry's own, one path component, never `.` or `..`.
    What a listing says is what a `readdir` needs and no more; an
    entry's size is a `stat` of its own."""

    name: str
    """The entry's name."""
    kind: Kind
    """File or directory."""


def encode_entry(entry: Entry) -> bytes:
    """The kind's byte, then the name behind its length."""
    name = prefixed.put(entry.name.encode("utf-8"))
    if name is None:
        raise ResponseEncodeError("name_length", len(entry.name.encode("utf-8")))
    return bytes((kind_byte(entry.kind),)) + name


def decode_entry(data: bytes) -> tuple[Entry, bytes]:
    """One entry off the front of `data`, and what follows it."""
    if not data:
        raise ResponseError("truncated")
    kind = kind_of(data[0])
    try:
        name, rest = prefixed.take(data[1:])
    except RequestError as cause:
        raise ResponseError("truncated") from cause
    return Entry(name=text(name, ResponseError("name_utf8")), kind=kind), rest

