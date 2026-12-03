"""What a mount could not do."""

from __future__ import annotations

from typing import Literal

__all__ = ["ExecuteError", "ExecuteErrorKind"]

ExecuteErrorKind = Literal["send", "request", "closed", "frame", "unanswered", "misrouted", "response", "refused"]
"""Why a mount did not happen, or was not answered."""

_MESSAGES: dict[ExecuteErrorKind, str] = {
    "send": "mount request could not be sent",
    "request": "mount request did not serialize",
    "closed": "the proxy connection ended before the mount was answered",
    "frame": "frame did not decode",
    "unanswered": "the proxy could not serve the mount",
    "misrouted": "a frame that cannot open a mount answered it",
    "response": "the mount's answer did not decode",
    "refused": "the proxy refused the mount",
}


class ExecuteError(Exception):
    """A mount that did not happen, or was not answered.

    `refused` is the proxy's own answer, its words carried as `refusal`:
    the path empty or the root, a path already mounted, a mount point it
    could not make, no FUSE on the host, a session that would not start.
    The rest are this end's: the request that would not encode
    (`request`) or send (`send`), the connection gone (`closed`), a frame
    that would not decode (`frame`), a finish with nothing before it
    (`unanswered`), a frame that cannot be the first on a main stream
    (`misrouted`), an answer it cannot read (`response`). The cause, where
    there is one, is beneath it."""

    kind: ExecuteErrorKind
    """Which."""
    refusal: str | None
    """The proxy's own words, on `refused`."""

    def __init__(self, kind: ExecuteErrorKind, refusal: str | None = None) -> None:
        super().__init__(_MESSAGES[kind])
        self.kind = kind
        self.refusal = refusal
