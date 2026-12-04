"""What a write could not do."""

from __future__ import annotations

from typing import Literal

from diverge_sdk.shared import error as shared_error

__all__ = ["ExecuteError", "ExecuteErrorKind"]

ExecuteErrorKind = Literal["send", "request", "closed", "frame", "unanswered", "misrouted", "response", "refused", "content"]
"""Why a write did not happen, or was not answered."""

_MESSAGES: dict[ExecuteErrorKind, str] = {
    "send": "a write request could not be sent",
    "request": "a write request did not serialize",
    "closed": "the proxy connection ended before the write was answered",
    "frame": "frame did not decode",
    "unanswered": "the proxy could not serve the write",
    "misrouted": "a frame that cannot open a write answered it",
    "response": "the write's answer did not decode",
    "refused": "the proxy refused the write",
    "content": "the content ended in an error before the write was whole",
}


class ExecuteError(Exception):
    """A write that did not happen, or was not answered.

    `refused` is the proxy's own answer, its words carried as `refusal`:
    the file did not land, and nothing partial did. The rest are this end's: the request that would not
    encode (`request`) or send (`send`, the `SendError` its cause), the
    connection gone (`closed`), a frame that would not decode (`frame`), a
    finish with nothing before it (`unanswered`: the proxy could not
    serve the request, and said nothing else), a frame that cannot be the
    first on a main stream (`misrouted`), an answer it cannot read
    (`response`). `content`: the content ended in an error before it
    was all sent: the write is abandoned, and the proxy discards what it
    wrote; the error, the content's own, is `refusal`."""

    kind: ExecuteErrorKind
    """Which."""
    refusal: shared_error.Error | None
    """The proxy's own words, on `refused`, and the content's error on `content`."""

    def __init__(self, kind: ExecuteErrorKind, refusal: shared_error.Error | None = None) -> None:
        super().__init__(_MESSAGES[kind])
        self.kind = kind
        self.refusal = refusal
