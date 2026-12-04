"""Where in a file, and how much: the fixed fields after a path."""

from __future__ import annotations

import struct

from .error import RequestError

__all__ = ["decode", "offset"]


def decode(data: bytes) -> tuple[int, int]:
    """An offset (`u64` big-endian) and a length (`u32` big-endian)."""
    if len(data) < 12:
        raise RequestError("truncated")
    return struct.unpack(">QI", data[:12])


def offset(data: bytes) -> tuple[int, bytes]:
    """An offset (`u64` big-endian), and what follows it."""
    if len(data) < 8:
        raise RequestError("truncated")
    return struct.unpack(">Q", data[:8])[0], data[8:]
