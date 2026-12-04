"""Truncate a mounted file."""

from __future__ import annotations

import struct
from typing import Annotated

from pydantic import Field

from diverge_sdk._model import Strict
from diverge_sdk.shared.containers.fuse._utf8 import text
from diverge_sdk.shared.containers.fuse.error import RequestError

__all__ = ["Truncate"]


class Truncate(Strict):
    """Set a file of the mount to `size` bytes, by its path. Answered
    with one `fuse.ack.Frame`.

    `[size: u64 BE][path: utf8...]`: the size precedes the path, so the
    path runs to the end and needs no prefix. On a file mount the path
    is empty."""

    path: str
    """The file's path inside the mount; empty for a file mount."""
    size: Annotated[int, Field(ge=0, le=0xFFFF_FFFF_FFFF_FFFF)]
    """The length the file has after, in bytes."""

    def encode(self) -> bytes:
        """Eight bytes and a path's own."""
        return struct.pack(">Q", self.size) + self.path.encode("utf-8")

    @staticmethod
    def decode(data: bytes) -> Truncate:
        """Decode from the bytes after the ask's tag."""
        if len(data) < 8:
            raise RequestError("truncated")
        size: int = struct.unpack(">Q", data[:8])[0]
        return Truncate(path=text(data[8:], RequestError("path_utf8")), size=size)
