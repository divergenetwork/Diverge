"""What a FUSE serve could not do."""

from __future__ import annotations

from typing import Literal

from diverge_sdk.shared import error as shared_error

__all__ = ["ExecuteError", "ExecuteErrorKind", "AskError", "AskErrorKind"]

ExecuteErrorKind = Literal["send", "request", "closed", "frame", "unanswered", "misrouted", "response", "refused"]
"""Why a FUSE serve did not happen, or was not answered."""

_MESSAGES: dict[ExecuteErrorKind, str] = {
    "send": "a FUSE serve request could not be sent",
    "request": "a FUSE serve request did not serialize",
    "closed": "the proxy connection ended before the FUSE serve was answered",
    "frame": "frame did not decode",
    "unanswered": "the proxy could not serve the FUSE serve",
    "misrouted": "a frame that cannot open a FUSE serve answered it",
    "response": "the FUSE serve's answer did not decode",
    "refused": "the proxy refused the FUSE serve",
}


class ExecuteError(Exception):
    """A FUSE serve that did not happen, or was not answered.

    `refused` is the proxy's own answer, its words carried as `refusal`:
    a path that is not a directory of the container, or one the proxy leaves out. The rest are this end's: the request that would not
    encode (`request`) or send (`send`, the `SendError` its cause), the
    connection gone (`closed`), a frame that would not decode (`frame`), a
    finish with nothing before it (`unanswered`: the proxy could not
    serve the request, and said nothing else), a frame that cannot be the
    first on a main stream (`misrouted`), an answer it cannot read
    (`response`)."""

    kind: ExecuteErrorKind
    """Which."""
    refusal: shared_error.Error | None
    """The proxy's own words, on `refused`."""

    def __init__(self, kind: ExecuteErrorKind, refusal: shared_error.Error | None = None) -> None:
        super().__init__(_MESSAGES[kind])
        self.kind = kind
        self.refusal = refusal


AskErrorKind = Literal["encode", "send", "unserved", "closed"]
"""Why an ask was not answered."""

_ASK: dict[AskErrorKind, str] = {
    "encode": "FUSE serve ask did not encode",
    "send": "FUSE serve ask could not be sent",
    "unserved": "the proxy could not serve the ask",
    "closed": "the proxy connection ended with the ask open",
}


class AskError(Exception):
    """An ask that was not answered: it did not encode, a path too long
    for its prefix (`encode`); it could not be sent, the scope or the
    connection gone (`send`); the proxy finished the channel with nothing
    before the finish, it could not serve the ask (`unserved`); or the
    connection went away with the ask open (`closed`)."""

    kind: AskErrorKind
    """Which."""

    def __init__(self, kind: AskErrorKind) -> None:
        super().__init__(_ASK[kind])
        self.kind = kind
