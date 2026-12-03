"""Opening a scope, and reading the first frame of its main stream.

Private: what every executor of the proxy's scopes shares before it has
an answer of its own to read: the request sent, and the one frame that
begins the main stream taken out of its envelope. Each endpoint turns a
`Failure` into its own `ExecuteError` of the same kind, the cause kept.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Literal

from diverge_sdk.wire.client.handle import Handle
from diverge_sdk.wire.client.scope import Scope
from diverge_sdk.wire.frame import server as server_frame
from diverge_sdk.wire.frame.error import FrameError

__all__ = ["Failure", "FailureKind", "open", "answer"]

FailureKind = Literal["request", "send", "closed", "frame", "unanswered", "misrouted"]
"""Why there is no answer yet: the request would not encode
(`request`) or the frame would not send (`send`); the connection ended
first (`closed`); a frame that would not decode (`frame`); a finish with
nothing before it (`unanswered`); or a frame that cannot open a main
stream (`misrouted`)."""


class Failure(Exception):
    """One of the `FailureKind`s, its cause beneath it."""

    kind: FailureKind
    """Which."""

    def __init__(self, kind: FailureKind) -> None:
        super().__init__(kind)
        self.kind = kind


async def open(handle: Handle, encode: Callable[[], bytes]) -> Scope:  # noqa: A001 - the Rust's word
    """Encode the request with `encode` and open a scope with it: the
    `request` failure where it will not encode, the `send` failure where
    the frame will not send."""
    try:
        payload = encode()
    except Exception as cause:
        raise Failure("request") from cause
    try:
        return await handle.send_request(payload)
    except Exception as cause:
        raise Failure("send") from cause


def answer(data: bytes | None) -> bytes:
    """One frame of a main stream, out of its envelope: a response's
    payload. Nothing, the connection gone, is `closed`; a finish with
    nothing before it is `unanswered`; anything else a frame this end
    cannot place."""
    if data is None:
        raise Failure("closed")
    try:
        frame = server_frame.decode(data)
    except FrameError as cause:
        raise Failure("frame") from cause
    if isinstance(frame, server_frame.Response):
        return frame.payload
    if isinstance(frame, server_frame.ResponseFinish):
        raise Failure("unanswered")
    raise Failure("misrouted")
