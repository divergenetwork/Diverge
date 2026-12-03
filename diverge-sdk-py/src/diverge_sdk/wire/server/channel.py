"""One channel a server opened inside a scope, and what comes back."""

from __future__ import annotations

from ..credit import Receiver
from .answer import answer

__all__ = ["Channel"]


class Channel:
    """A channel this end opened inside a scope, and what comes back on
    it: what `ScopeHandle.send_channel_request` gives back. The request
    has gone out, and the session is holding the other end of
    `response_receiver`. The number is this end's; the client counts its
    own channels separately.

    Read it or let go of it. `response_receiver` holds one frame ahead of
    its reader, and the client sends the next only when this end has
    taken the last (see `wire.credit`). Letting go of it (`close`) sends
    the client nothing: no server cancels what its client answers (see
    `wire.cancel`), and what the client still sends on the channel is
    discarded where it lands."""

    __slots__ = ("channel", "response_receiver")

    def __init__(self, channel: int, response_receiver: Receiver[bytes]) -> None:
        self.channel = channel
        """The channel's number, chosen by this end; meaningful only
        inside the scope it was opened in."""
        self.response_receiver = response_receiver
        """The client's answer, frame by frame: whole frames, headers
        included, to the finish; ending without one means the connection
        went first, or the scope did."""

    async def discard(self) -> None:
        """Take every answer still to come and keep none of it, to the
        channel's finish. The rules:

        1. This end sends its client no cancel, and an answer it stopped
           reading would leave the client without room, waiting. So it
           goes on taking: every frame is taken as it comes, which gives
           its room back, and dropped.
        2. It ends where the answer does: at the channel's finish, or at
           the scope's or the connection's end.
        3. The client stops of its own accord, at the outcome it is
           given."""
        while True:
            data = await self.response_receiver.recv()
            if data is None or answer(data) == "finish":
                return

    def close(self) -> None:
        """Let go of the channel, the Rust's drop: what is queued is
        dropped and nothing more is read. The client is told nothing."""
        self.response_receiver.close()
