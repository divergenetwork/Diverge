"""A message sent, its answer not yet come."""

from __future__ import annotations

from typing import Literal

from diverge_sdk.wire.credit import Receiver
from diverge_sdk.wire.frame import server as server_frame
from diverge_sdk.wire.frame.error import FrameError

from ...server import response
from .cancel import Cancel

__all__ = ["Sending", "WaitError", "WaitErrorKind"]

WaitErrorKind = Literal["closed", "frame", "misrouted", "response"]
"""Why a message's answer was not read."""


class WaitError(Exception):
    """A message's answer that was not read: the connection ended first
    (`closed`); a frame that would not decode (`frame`); a frame that
    cannot be on a main stream (`misrouted`); or an answer that is not a
    message's (`response`)."""

    kind: WaitErrorKind
    """Which."""

    def __init__(self, kind: WaitErrorKind) -> None:
        super().__init__(
            {
                "closed": "the connection ended before the message was answered",
                "frame": "the answer did not decode",
                "misrouted": "a frame that cannot be on a main stream arrived",
                "response": "the answer did not parse",
            }[kind]
        )
        self.kind = kind


class Sending:
    """A message sent, its answer not yet come: `wait` reads the one
    answer, and `cancel` ends the scope where the cancel arrives. A
    scope nobody waits on stalls its sender."""

    __slots__ = ("_cancel", "_receiver")

    def __init__(self, cancel: Cancel, receiver: Receiver[bytes]) -> None:
        self._cancel = cancel
        self._receiver = receiver

    def cancel(self) -> Cancel:
        """The message's cancel: the scope ends where it arrives, with the
        finish alone, and nothing says whether the receiver had taken the
        message."""
        return self._cancel

    async def wait(self) -> response.Frame | None:
        """The one answer, or `None` for a scope finished with none (the
        cancel arrived first, or the request was not served). The finish
        after an answer is read by nobody."""
        data = await self._receiver.recv()
        self._receiver.disarm()
        if data is None:
            raise WaitError("closed")
        try:
            frame = server_frame.decode(data)
        except FrameError as cause:
            raise WaitError("frame") from cause
        if isinstance(frame, server_frame.Response):
            try:
                return response.decode(frame.payload)
            except Exception as cause:
                raise WaitError("response") from cause
        if isinstance(frame, server_frame.ResponseFinish):
            return None
        raise WaitError("misrouted")
