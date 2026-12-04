"""What a tree could not do before its scope was open."""

from __future__ import annotations

from typing import Literal

__all__ = ["ExecuteError", "ExecuteErrorKind"]

ExecuteErrorKind = Literal["send", "request"]
"""Why the request did not go out."""


class ExecuteError(Exception):
    """A tree that could not be opened: the request could not be sent
    (`send`, the `SendError` its cause), or did not serialize
    (`request`). Everything after the opening is the stream's to
    report."""

    kind: ExecuteErrorKind
    """Which."""

    def __init__(self, kind: ExecuteErrorKind) -> None:
        super().__init__("tree request could not be sent" if kind == "send" else "tree request did not serialize")
        self.kind = kind
