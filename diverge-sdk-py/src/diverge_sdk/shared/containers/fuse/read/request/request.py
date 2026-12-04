"""The ask: the mount, the file's path in it, and which piece."""

from __future__ import annotations

import struct
from typing import Annotated

from pydantic import Field

from diverge_sdk._model import Model

from ... import piece, prefixed
from ..._utf8 import text
from ...error import RequestError
from ...target import put_id, put_path

__all__ = ["Request", "encode", "decode"]


class Request(Model):
    """Read at most `length` bytes of a file of a mount from `offset`, by
    the mount's id and the file's path in it: `[id_len: u16 BE][id...]
    [path_len: u16 BE][path...][offset: u64 BE][length: u32 BE]`.
    Answered with one `read.response.Frame`.

    Fixed fields follow the path, so the path carries a length prefix
    here. On a file mount the path is empty. The piece is what the
    kernel asked the mount for (one `read(2)`, one ask) and the answer
    is at most `length` bytes: fewer at the end of the file, and none at
    or past it. Nothing is read ahead, and nothing is kept: the next
    piece is the next ask."""

    id: str
    """The mount's id."""
    path: str
    """The file's path inside the mount; empty for a file mount."""
    offset: Annotated[int, Field(ge=0, le=0xFFFF_FFFF_FFFF_FFFF)]
    """Where the piece starts, in bytes."""
    length: Annotated[int, Field(ge=0, le=0xFFFF_FFFF)]
    """How many bytes the piece is at most: fewer come back at the end
    of the file."""


def encode(request: Request) -> bytes:
    """The id and the path behind their lengths, then the offset and the
    length."""
    return put_id(request.id) + put_path(request.path) + struct.pack(">QI", request.offset, request.length)


def decode(data: bytes) -> Request:
    """A request out of its bytes."""
    id_, rest = prefixed.take(data)
    path, rest = prefixed.take(rest)
    offset, length = piece.decode(rest)
    return Request(
        id=text(id_, RequestError("id_utf8")),
        path=text(path, RequestError("path_utf8")),
        offset=offset,
        length=length,
    )
