"""Why a frontend did not open."""

from __future__ import annotations

from typing import Literal

__all__ = ["ExecuteError", "ExecuteErrorKind"]

ExecuteErrorKind = Literal["send", "request"]
"""Why the request did not go out."""


class ExecuteError(Exception):
    """The request did not go out: the wire did not take it (`send`, the
    `SendError` its cause), or it did not serialize (`request`)."""

    kind: ExecuteErrorKind
    """Which."""

    def __init__(self, kind: ExecuteErrorKind) -> None:
        super().__init__("a frontend request could not be sent" if kind == "send" else "a frontend request did not serialize")
        self.kind = kind
