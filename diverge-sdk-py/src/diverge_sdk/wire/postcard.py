"""Postcard, where the rest of the wire is JSON.

The Rust writes some payloads with the `postcard` crate: no field
names, every length and integer a varint, an enum its variant's INDEX,
the members in the order the type declares them. This is the format,
read and written by hand: unsigned varints (LEB128), signed ones
(zigzag, then LEB128), single bytes, booleans, options, strings, byte
strings, sequences, and IEEE floats little-endian.
"""

from __future__ import annotations

import struct
from collections.abc import Callable, Iterable
from typing import Literal, TypeVar

__all__ = ["PostcardError", "PostcardErrorKind", "Reader", "Writer"]

T = TypeVar("T")

PostcardErrorKind = Literal["truncated", "varint", "bool", "option", "utf8", "trailing"]
"""Why postcard bytes could not be read."""

_MAX_VARINT = 10


class PostcardError(Exception):
    """Bytes that are not the type being read."""

    kind: PostcardErrorKind

    def __init__(self, kind: PostcardErrorKind) -> None:
        super().__init__(f"postcard: {kind}")
        self.kind = kind


class Reader:
    """A reader over one payload, consuming it front to back."""

    __slots__ = ("_data", "_at")

    def __init__(self, data: bytes) -> None:
        self._data = data
        self._at = 0

    def _take(self, count: int) -> bytes:
        end = self._at + count
        if end > len(self._data):
            raise PostcardError("truncated")
        out = self._data[self._at : end]
        self._at = end
        return out

    def u8(self) -> int:
        """One byte, as it is."""
        return self._take(1)[0]

    def varint(self) -> int:
        """An unsigned varint: LEB128, at most ten bytes, at most 64 bits."""
        value = 0
        for index in range(_MAX_VARINT):
            byte = self.u8()
            value |= (byte & 0x7F) << (7 * index)
            if not byte & 0x80:
                if value >> 64:
                    raise PostcardError("varint")
                return value
        raise PostcardError("varint")

    def signed(self) -> int:
        """A signed varint: zigzag, then LEB128."""
        value = self.varint()
        return (value >> 1) ^ -(value & 1)

    def bool(self) -> bool:
        """One byte, `0` or `1`."""
        byte = self.u8()
        if byte > 1:
            raise PostcardError("bool")
        return byte == 1

    def option(self, read: Callable[[Reader], T]) -> T | None:
        """A `0` for none, or a `1` and then the value `read`."""
        byte = self.u8()
        if byte == 0:
            return None
        if byte != 1:
            raise PostcardError("option")
        return read(self)

    def bytes(self) -> bytes:
        """A varint length, then that many bytes."""
        return self._take(self.varint())

    def string(self) -> str:
        """A varint length, then that many bytes of UTF-8."""
        try:
            return self.bytes().decode("utf-8")
        except UnicodeDecodeError as cause:
            raise PostcardError("utf8") from cause

    def seq(self, read: Callable[[Reader], T]) -> list[T]:
        """A varint count, then that many elements `read`."""
        return [read(self) for _ in range(self.varint())]

    def f32(self) -> float:
        """Four bytes, little-endian."""
        return struct.unpack("<f", self._take(4))[0]

    def f64(self) -> float:
        """Eight bytes, little-endian."""
        return struct.unpack("<d", self._take(8))[0]

    def rest(self) -> bytes:
        """Every byte not yet read, taken."""
        out = self._data[self._at :]
        self._at = len(self._data)
        return out

    def end(self) -> None:
        """Nothing left: a payload with bytes after its type is `trailing`."""
        if self._at != len(self._data):
            raise PostcardError("trailing")


class Writer:
    """A writer building one payload, member by member."""

    __slots__ = ("_out",)

    def __init__(self) -> None:
        self._out = bytearray()

    def u8(self, value: int) -> Writer:
        """One byte, as it is."""
        self._out.append(value)
        return self

    def varint(self, value: int) -> Writer:
        """An unsigned varint: LEB128. The value is 0 to 2**64 - 1."""
        if not 0 <= value < 1 << 64:
            raise ValueError(f"not an unsigned 64-bit integer: {value}")
        while value >= 0x80:
            self._out.append((value & 0x7F) | 0x80)
            value >>= 7
        self._out.append(value)
        return self

    def signed(self, value: int) -> Writer:
        """A signed varint: zigzag, then LEB128."""
        if not -(1 << 63) <= value < 1 << 63:
            raise ValueError(f"not a signed 64-bit integer: {value}")
        return self.varint((value << 1) ^ (value >> 63) if value < 0 else value << 1)

    def bool(self, value: bool) -> Writer:
        """One byte, `0` or `1`."""
        self._out.append(1 if value else 0)
        return self

    def option(self, value: T | None, write: Callable[[Writer, T], object]) -> Writer:
        """A `0` for none, or a `1` and then the value, written."""
        if value is None:
            self._out.append(0)
        else:
            self._out.append(1)
            write(self, value)
        return self

    def bytes(self, value: bytes) -> Writer:
        """A varint length, then the bytes."""
        self.varint(len(value))
        self._out += value
        return self

    def string(self, value: str) -> Writer:
        """A varint length, then the UTF-8."""
        return self.bytes(value.encode("utf-8"))

    def seq(self, items: Iterable[T], write: Callable[[Writer, T], object]) -> Writer:
        """A varint count, then every element, written."""
        listed = list(items)
        self.varint(len(listed))
        for item in listed:
            write(self, item)
        return self

    def f32(self, value: float) -> Writer:
        """Four bytes, little-endian."""
        self._out += struct.pack("<f", value)
        return self

    def f64(self, value: float) -> Writer:
        """Eight bytes, little-endian."""
        self._out += struct.pack("<d", value)
        return self

    def raw(self, value: bytes) -> Writer:
        """Bytes as they are, with no length: a payload's tail."""
        self._out += value
        return self

    def finish(self) -> bytes:
        """The payload."""
        return bytes(self._out)
