"""Why a frame could not be decoded, and the header it is decoded by."""

from __future__ import annotations

import struct
from dataclasses import dataclass
from typing import Literal

__all__ = ["HEADER_LEN", "FrameError", "FrameErrorKind", "Header", "split_header", "join_header"]

HEADER_LEN = 1 + 4 + 4
"""The bytes a header occupies: `type` plus `scope` plus `channel`. A
constant, which is the point of a fixed header: the payload starts at
a known offset rather than wherever a parse happened to finish."""

FrameErrorKind = Literal["truncated", "unknown_type"]
"""Why a frame could not be read: the two envelope failures."""

_HEADER = struct.Struct(">BII")


class FrameError(Exception):
    """A frame that could not be read: fewer than `HEADER_LEN` bytes, or
    a `type` this side does not read, which includes a type only the
    OTHER side sends. Both are about the ENVELOPE, and there is no
    third: every payload is bytes here, and what a payload's own
    decoder makes of it is reported by that decoder."""

    kind: FrameErrorKind
    """Which of the two."""
    type: int | None
    """The type byte, for `unknown_type`."""

    def __init__(self, kind: FrameErrorKind, type: int | None = None) -> None:
        super().__init__("frame is shorter than its header" if kind == "truncated" else f"unknown frame type {type}")
        self.kind = kind
        self.type = type


@dataclass(frozen=True, slots=True)
class Header:
    """A frame taken apart: its header's three fields and the rest."""

    type: int
    """The frame type."""
    scope: int
    """The scope the frame belongs to."""
    channel: int
    """The channel inside it; `0` for the scope's own stream."""
    payload: bytes
    """Everything after the header: the payload, as given."""


def split_header(data: bytes) -> Header:
    """Split a frame's header off the front. Shared by both directions:
    the header is the same bytes whoever sent it, and only the MEANING
    of `type` differs. A frame shorter than the header is `truncated`."""
    if len(data) < HEADER_LEN:
        raise FrameError("truncated")
    kind, scope, channel = _HEADER.unpack_from(data)
    return Header(kind, scope, channel, bytes(data[HEADER_LEN:]))


def join_header(type: int, scope: int, channel: int, payload: bytes = b"") -> bytes:
    """One frame: the nine bytes of header, then `payload`. A frame
    carrying nothing is the header alone."""
    return _HEADER.pack(type, scope, channel) + payload
