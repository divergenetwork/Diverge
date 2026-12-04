"""The ask: the mount, the file's path in it, the offset, and the bytes."""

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
    """Write a piece of a file of a mount in place at `offset`, by the
    mount's id and the file's path in it: `[id_len: u16 BE][id...]
    [path_len: u16 BE][path...][offset: u64 BE][bytes...]`. Answered with
    one ack `Frame`.

    The bytes follow the path, so the path carries a length prefix here.
    On a file mount the path is empty. The piece is what the kernel
    handed the mount (one `write(2)`, one ask, at most `CHUNK_SIZE`) and
    it lands where it says: a file that does not exist yet is made by
    this, one shorter than the offset is extended with zeros to it, and
    the bytes at and after the offset are replaced by these. Nothing is
    held back for a close: the file changes as the pieces arrive, and a
    `truncate` is how it gets shorter."""

    id: str
    """The mount's id."""
    path: str
    """The file's path inside the mount; empty for a file mount."""
    offset: Annotated[int, Field(ge=0, le=0xFFFF_FFFF_FFFF_FFFF)]
    """Where the bytes land, in bytes from the start."""
    bytes: bytes
    """What is written, verbatim."""


def encode(request: Request) -> bytes:
    """The id and the path behind their lengths, the offset, then the
    bytes."""
    return put_id(request.id) + put_path(request.path) + struct.pack(">Q", request.offset) + request.bytes


def decode(data: bytes) -> Request:
    """A request out of its bytes."""
    id_, rest = prefixed.take(data)
    path, rest = prefixed.take(rest)
    offset, written = piece.offset(rest)
    return Request(
        id=text(id_, RequestError("id_utf8")),
        path=text(path, RequestError("path_utf8")),
        offset=offset,
        bytes=written,
    )
