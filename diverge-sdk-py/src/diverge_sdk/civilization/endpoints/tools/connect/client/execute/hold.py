"""A hold on the tool, as the client holds it."""

from __future__ import annotations

from types import TracebackType
from typing import Literal

from diverge_sdk.shared import error as shared_error
from diverge_sdk.wire.credit import Receiver
from diverge_sdk.wire.frame import server as server_frame
from diverge_sdk.wire.frame.error import FrameError

from ...server.channel_response import hold

__all__ = ["Hold", "HoldError", "HoldErrorKind"]

HoldErrorKind = Literal["send", "closed", "frame", "unanswered", "response", "refused"]
"""Why a hold is not held."""

_SAYS: dict[HoldErrorKind, str] = {
    "send": "the hold never went out",
    "closed": "the connection ended before the hold was answered",
    "frame": "a frame on the hold's channel did not read",
    "unanswered": "the civilization finished the hold without answering it",
    "response": "the hold's answer did not read",
    "refused": "the tool is not held",
}


def _says(kind: HoldErrorKind, error: shared_error.Error) -> str:
    """What the error says: for `refused`, with the civilization's own error
    after it, as compact JSON."""
    if kind != "refused":
        return _SAYS[kind]
    try:
        told = shared_error.encode(error).decode("utf-8")
    except Exception:
        told = repr(error)
    return f"{_SAYS[kind]}: {told}"


class HoldError(Exception):
    """Why a hold is not held.

    - `send`: the hold never went out; the wire's `SendError` is the
      cause.
    - `closed`: the connection ended before the answer.
    - `frame`: a frame on the channel did not read.
    - `unanswered`: the channel finished with nothing before it: the
      civilization served no hold.
    - `response`: the answer did not read; the decoder's error is the
      cause.
    - `refused`: the civilization's answer: the tool could not be started, and
      nothing is held. Its error is in `error`."""

    kind: HoldErrorKind
    """Which."""
    error: shared_error.Error
    """The civilization's own error, on `refused`; `None` otherwise."""

    def __init__(self, kind: HoldErrorKind, error: shared_error.Error = None) -> None:
        super().__init__(_says(kind, error))
        self.kind = kind
        self.error = error


class Hold:
    """One hold on the tool a connect is open on, from its `"held"` on
    (see `server.channel_response.hold.Frame`): what `ExecuteHandle.hold`
    hands back. The rules:

    1. **The tool is held while this lives.** The civilization holds the tool
       from the answer this was made at until the hold's channel
       finishes.
    2. **Letting go of it lets the tool go.** The Rust's drop is `close`,
       or leaving an `async with`: before its channel's finish, it sends
       the hold's cancel by itself (see `wire.cancel`) and the civilization
       holds the tool for it no more. Nothing else lets a hold go but
       the connect's own end: a `Hold` that is not closed keeps the tool
       held until the connect ends, since nothing in this language runs
       on its own when an object is dropped.
    3. **The civilization may end it.** `ended` returns when the channel
       finishes with no cancel sent, or the connection ends: the tool is
       held for this no more, and whoever still wants it held asks for
       another."""

    __slots__ = ("_channel",)

    def __init__(self, channel: Receiver[bytes]) -> None:
        """Take the hold's channel: its reader, armed with its cancel."""
        self._channel = channel

    async def ended(self) -> None:
        """Rule 3: returns once the hold is over by the civilization's word, or
        the connection has ended. It lets nothing go: that is `close`. A
        hold another task closes while this waits is over as well, and
        this returns then; once the hold is over it returns at once."""
        while True:
            data = await self._channel.recv()
            if data is None:
                return
            try:
                frame = server_frame.decode(data)
            except FrameError:
                return
            if isinstance(frame, server_frame.ChannelResponseFinish):
                return

    def close(self) -> None:
        """Rule 2: let the hold go. Before its channel's finish, the
        hold's cancel is sent by itself. Twice, or after the finish, is
        nothing."""
        self._channel.close()

    async def __aenter__(self) -> Hold:
        return self

    async def __aexit__(
        self, kind: type[BaseException] | None, value: BaseException | None, traceback: TracebackType | None
    ) -> None:
        self.close()


async def answered(channel: Receiver[bytes]) -> Hold:
    """Reads the answer a hold's channel leads with: the `Hold` where the
    civilization holds the tool, else the `HoldError` saying why not. Anything
    but the `Hold` lets go of the channel, as the Rust drops it, which
    sends the hold's cancel where the channel has not finished: a
    failure, and the task awaiting this cancelled while it waits."""
    try:
        return await _answered(channel)
    except BaseException:
        channel.close()
        raise


async def _answered(channel: Receiver[bytes]) -> Hold:
    """`answered`, with the channel left as it is."""
    while True:
        data = await channel.recv()
        if data is None:
            raise HoldError("closed")
        try:
            frame = server_frame.decode(data)
        except FrameError as cause:
            raise HoldError("frame") from cause
        if isinstance(frame, server_frame.ChannelResponse):
            try:
                answer = hold.decode(frame.payload)
            except Exception as cause:
                raise HoldError("response") from cause
            if isinstance(answer, hold.ErrorVariant):
                raise HoldError("refused", answer.error)
            return Hold(channel)
        if isinstance(frame, server_frame.ChannelResponseFinish):
            raise HoldError("unanswered")
