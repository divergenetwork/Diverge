"""Why the answer could not be read."""

from __future__ import annotations

from typing import Literal

from diverge_sdk.wire.decode import DecodeError

__all__ = ["FrameError", "FrameErrorKind"]

FrameErrorKind = Literal["empty", "byte", "trailing", "name"]
"""Which way a has answer is not the byte `0` alone, or the byte `1`
and a name: `empty`, no byte at all; `byte`, a first byte that is
neither `0` nor `1`; `trailing`, the byte `0` with bytes after it;
`name`, the byte `1` with no name after it, or with bytes that are not
UTF-8."""


class FrameError(DecodeError):
    """A has answer that could not be read: a `DecodeError` of kind
    `body` (`empty` for no byte at all), saying which way in `which`."""

    which: FrameErrorKind
    """Which way."""
    byte: int | None
    """The first byte, for `byte`."""

    def __init__(self, which: FrameErrorKind, byte: int | None = None) -> None:
        super().__init__("empty" if which == "empty" else "body")
        self.args = (
            "has answer is empty"
            if which == "empty"
            else f"has answer byte {byte} is neither 0 nor 1"
            if which == "byte"
            else "has answer 0 has bytes after it"
            if which == "trailing"
            else "has answer 1 has no name after it, or one that is not UTF-8",
        )
        self.which = which
        self.byte = byte
