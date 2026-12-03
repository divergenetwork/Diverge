"""A run of bytes behind its two-byte length: how an id, and a path
that something follows, are carried."""

from __future__ import annotations

import struct

from .error import RequestError

__all__ = ["LEN", "put", "take"]

LEN = 2
"""The prefix: a `u16`, big-endian."""


def put(data: bytes) -> bytes | None:
    """The prefix, then `data`; `None` when `data` is longer than a
    `u16` can say."""
    if len(data) > 0xFFFF:
        return None
    return struct.pack(">H", len(data)) + data


def take(data: bytes) -> tuple[bytes, bytes]:
    """The run the prefix at the front of `data` says, and what follows
    it; `RequestError("truncated")` when `data` is shorter than that."""
    if len(data) < LEN:
        raise RequestError("truncated")
    length = struct.unpack(">H", data[:LEN])[0]
    rest = data[LEN:]
    if len(rest) < length:
        raise RequestError("truncated")
    return rest[:length], rest[length:]
