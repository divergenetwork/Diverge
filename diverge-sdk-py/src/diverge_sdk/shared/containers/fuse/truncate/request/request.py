"""The ask: the mount, the size, and the file's path in it."""

from __future__ import annotations

import struct
from typing import Annotated

from pydantic import Field

from diverge_sdk._model import Model

from ... import piece, prefixed
from ..._utf8 import text
from ...error import RequestError
from ...target import put_id

__all__ = ["Request", "encode", "decode"]


class Request(Model):
    """Set a file of a mount to `size` bytes, by the mount's id and the
    file's path in it: `[id_len: u16 BE][id...][size: u64 BE][path...]`.
    Answered with one ack `Frame`.

    The size precedes the path, so the path runs to the end and needs no
    prefix. On a file mount the path is empty. A file longer than `size`
    loses its tail; one shorter gains zeros; a file that does not exist
    yet is made, of that length."""

    id: str
    """The mount's id."""
    path: str
    """The file's path inside the mount; empty for a file mount."""
    size: Annotated[int, Field(ge=0, le=0xFFFF_FFFF_FFFF_FFFF)]
    """The length the file has after, in bytes."""


def encode(request: Request) -> bytes:
    """The id behind its length, the size, then the path."""
    return put_id(request.id) + struct.pack(">Q", request.size) + request.path.encode("utf-8")


def decode(data: bytes) -> Request:
    """A request out of its bytes."""
    id_, rest = prefixed.take(data)
    size, path = piece.offset(rest)
    return Request(id=text(id_, RequestError("id_utf8")), path=text(path, RequestError("path_utf8")), size=size)
