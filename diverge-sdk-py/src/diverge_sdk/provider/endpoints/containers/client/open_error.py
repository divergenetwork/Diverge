"""A client-opened channel that never opened."""

from __future__ import annotations

from typing import Literal, TypeAlias

__all__ = ["OpenError", "OpenErrorKind"]

OpenErrorKind: TypeAlias = Literal["request", "send"]
"""Why a channel request did not go out."""


class OpenError(Exception):
    """A channel request that did not go out.

    Two ways, and both are before the wire: the frame would not serialize
    (`request`), or the write failed (`send`, the `SendError` its cause;
    see it for the reasons, only one of which is about this scope rather
    than the whole connection). Everything a provider might object to is
    objected to afterwards, on the channel, and the channel's own reader
    reports it."""

    kind: OpenErrorKind
    """Which."""

    def __init__(self, kind: OpenErrorKind) -> None:
        super().__init__(
            "channel request did not serialize" if kind == "request" else "the channel request never went out"
        )
        self.kind = kind
