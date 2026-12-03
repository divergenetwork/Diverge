"""Write a piece of a mounted file."""

from __future__ import annotations

import struct
from typing import Annotated

from pydantic import Field

from diverge_sdk._model import Strict
from diverge_sdk.shared.containers.fuse import piece, prefixed
from diverge_sdk.shared.containers.fuse._utf8 import text
from diverge_sdk.shared.containers.fuse.error import RequestError
from diverge_sdk.shared.containers.fuse.target import put_path

__all__ = ["Write"]


class Write(Strict):
    """Write a piece of a file of the mount in place at `offset`, by its
    path. Answered with one `fuse.ack.Frame`.

    `[path_len: u16 BE][path: utf8...][offset: u64 BE][bytes...]`: the
    bytes follow the path, so the path carries a length prefix here. On
    a file mount the path is empty. One `write(2)`, one ask: a file that
    does not exist yet is made by this, one shorter than the offset is
    extended to it, and the bytes at and after the offset are
    replaced."""

    path: str
    """The file's path inside the mount; empty for a file mount."""
    offset: Annotated[int, Field(ge=0, le=0xFFFF_FFFF_FFFF_FFFF)]
    """Where the piece lands, in bytes from the file's start."""
    bytes: bytes
    """The piece, verbatim. Empty writes nothing and makes the file."""

    def encode(self) -> bytes:
        """The path behind its length, the offset, the bytes. One way to
        fail: a path longer than its prefix holds."""
        return put_path(self.path) + struct.pack(">Q", self.offset) + self.bytes

    @staticmethod
    def decode(data: bytes) -> Write:
        """Decode from the bytes after the ask's tag."""
        path, rest = prefixed.take(data)
        offset, written = piece.offset(rest)
        return Write(path=text(path, RequestError("path_utf8")), offset=offset, bytes=written)
