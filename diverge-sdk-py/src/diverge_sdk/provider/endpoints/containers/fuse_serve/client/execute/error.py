"""What a container FUSE serve could not do."""

from __future__ import annotations

from typing import Literal

from diverge_sdk.shared import error as shared_error

__all__ = ["ExecuteError", "ExecuteErrorKind", "AskError", "AskErrorKind"]

ExecuteErrorKind = Literal["send", "request", "closed", "frame", "unanswered", "misrouted", "response", "refused"]
"""Why a container FUSE serve did not open."""

_EXECUTE: dict[ExecuteErrorKind, str] = {
    "send": "container FUSE serve request could not be sent",
    "request": "container FUSE serve request did not serialize",
    "closed": "the connection ended before the container FUSE serve was answered",
    "frame": "frame did not decode",
    "unanswered": "the provider could not serve the container",
    "misrouted": "a frame that cannot open a FUSE serve answered it",
    "response": "the container FUSE serve response did not decode",
    "refused": "the provider refused to serve the container",
}


class ExecuteError(Exception):
    """A container FUSE serve that did not open, or was not answered.

    `send`: the request could not be sent (a `SendError` its cause).
    `request`: the request did not serialize. `closed`: the connection
    went away before the provider answered. `frame`: a frame that would
    not decode. `unanswered`: the provider finished the scope with
    nothing before the finish: it could not serve the request, and said
    nothing else. `misrouted`: a frame that cannot be the first on a
    main stream. `response`: the provider's answer did not decode.
    `refused`: the provider refused to serve, in its own words, carried
    as `refusal`: no container of the caller's runs under the id, the
    path is not a directory of it, or the proxy would not serve it."""

    kind: ExecuteErrorKind
    """Which."""
    refusal: shared_error.Error | None
    """The provider's own words, on `refused`."""

    def __init__(self, kind: ExecuteErrorKind, refusal: shared_error.Error | None = None) -> None:
        super().__init__(_EXECUTE[kind])
        self.kind = kind
        self.refusal = refusal


AskErrorKind = Literal["encode", "send", "unserved", "closed"]
"""Why an ask was not answered."""

_ASK: dict[AskErrorKind, str] = {
    "encode": "container FUSE serve ask did not encode",
    "send": "container FUSE serve ask could not be sent",
    "unserved": "the provider could not serve the ask",
    "closed": "the connection ended with the ask open",
}


class AskError(Exception):
    """An ask that was not answered. `encode`: the ask did not encode, a
    path too long for its prefix. `send`: the ask could not be sent, the
    scope, or the connection, is gone. `unserved`: the provider finished
    the channel with nothing before the finish: it could not serve the
    ask. `closed`: the connection went away with the ask open."""

    kind: AskErrorKind
    """Which."""

    def __init__(self, kind: AskErrorKind) -> None:
        super().__init__(_ASK[kind])
        self.kind = kind
