"""How a type becomes a payload's bytes.

A payload is never sent alone: it goes out behind a nine-byte header,
and what an endpoint's `encode` hands back is the payload alone. Nearly
every payload is one tag byte and then JSON, which is what these
helpers write; postcard has its own module.
"""

from __future__ import annotations

import json as _json
from collections.abc import Callable
from typing import Any, TypeAlias, TypeVar

from pydantic import BaseModel, TypeAdapter

__all__ = ["Encode", "json", "tagged", "utf8", "Writer"]

T = TypeVar("T")

Encode: TypeAlias = Callable[[T], bytes]
"""An encoder: a value to the payload bytes that carry it. The Rust's
`Encode` trait, as the function beside each type that implements it:
by value, since a payload is bytes and Python has no borrow to save."""


def utf8(text: str) -> bytes:
    """`text` as UTF-8."""
    return text.encode("utf-8")


def json(value: Any, adapter: TypeAdapter[Any] | None = None) -> bytes:
    """`value` as compact JSON in UTF-8: byte for byte what serde_json
    writes for the same value. A model is written by its own
    serializer (wire names, skipped members left out); a union is
    written by the `adapter` that states it; anything else is plain
    JSON with no space after a separator and nothing escaped that need
    not be."""
    if adapter is not None:
        return adapter.dump_json(value, by_alias=True)
    if isinstance(value, BaseModel):
        return value.model_dump_json(by_alias=True).encode("utf-8")
    return _json.dumps(value, separators=(",", ":"), ensure_ascii=False).encode("utf-8")


def tagged(tag: int, body: bytes | None = None) -> bytes:
    """One tag byte, then `body`, or the tag alone for a variant that
    carries nothing: the shape of every tagged payload on the wire."""
    if not 0 <= tag <= 0xFF:
        raise ValueError(f"a tag is one byte, and {tag} is not")
    return bytes((tag,)) if body is None else bytes((tag,)) + body


class Writer:
    """Where a payload writes itself: a buffer that can only be
    APPENDED to. A frame's header is written first and its payload
    appended behind it, and nothing on this surface can reach a byte
    that was already there."""

    __slots__ = ("_buffer",)

    def __init__(self, capacity: int = 64) -> None:
        del capacity
        self._buffer = bytearray()

    def extend_from_slice(self, data: bytes) -> None:
        """Append bytes."""
        self._buffer += data

    def reserve(self, additional: int) -> None:
        """Reserve room for `additional` more bytes. A Python buffer
        grows by itself; this exists so the Rust's callers read the
        same here."""
        del additional

    def len(self) -> int:
        """How many bytes this writer has appended."""
        return len(self._buffer)

    def is_empty(self) -> bool:
        """Whether nothing has been appended yet."""
        return not self._buffer

    def bytes(self) -> bytes:
        """What was written, copied out."""
        return bytes(self._buffer)
