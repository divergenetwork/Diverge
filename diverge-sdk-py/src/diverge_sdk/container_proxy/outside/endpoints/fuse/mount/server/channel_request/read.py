"""Read a piece of a mounted file."""

from __future__ import annotations

import struct
from typing import Annotated

from pydantic import Field

from diverge_sdk._model import Strict
from diverge_sdk.shared.containers.fuse import piece, prefixed
from diverge_sdk.shared.containers.fuse._utf8 import text
from diverge_sdk.shared.containers.fuse.error import RequestError
from diverge_sdk.shared.containers.fuse.target import put_path

__all__ = ["Read"]


class Read(Strict):
    """Read at most `length` bytes of a file of the mount from `offset`,
    by its path. Answered with one `fuse.read.response.Frame`.

    `[path_len: u16 BE][path: utf8...][offset: u64 BE][length: u32 BE]`:
    fixed fields follow the path, so the path carries a length prefix
    here. On a file mount the path is empty. One `read(2)`, one ask."""

    path: str
    """The file's path inside the mount; empty for a file mount."""
    offset: Annotated[int, Field(ge=0, le=0xFFFF_FFFF_FFFF_FFFF)]
    """Where the piece starts, in bytes from the file's start."""
    length: Annotated[int, Field(ge=0, le=0xFFFF_FFFF)]
    """How many bytes at most."""

    def encode(self) -> bytes:
        """The path behind its length, the offset, the length. One way to
        fail: a path longer than its prefix holds, the
        `RequestEncodeError` of kind `path_length`."""
        return put_path(self.path) + struct.pack(">QI", self.offset, self.length)

    @staticmethod
    def decode(data: bytes) -> Read:
        """Decode from the bytes after the ask's tag: fewer bytes than
        the fixed part promises is `RequestError("truncated")`, a path
        that is not UTF-8 `RequestError("path_utf8")`."""
        path, rest = prefixed.take(data)
        offset, length = piece.decode(rest)
        return Read(path=text(path, RequestError("path_utf8")), offset=offset, length=length)
