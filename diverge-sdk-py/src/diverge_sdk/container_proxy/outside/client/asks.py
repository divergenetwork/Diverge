"""The channels a proxy opens on a scope, as a stream."""

from __future__ import annotations

from collections.abc import AsyncIterator, Callable
from typing import Generic, TypeVar

from diverge_sdk.wire.credit import Receiver
from diverge_sdk.wire.frame import server as server_frame
from diverge_sdk.wire.frame.error import FrameError

__all__ = ["Asks"]

A = TypeVar("A")


class Asks(Generic[A]):
    """Every channel the proxy opens on one scope, as it opens it: the
    proxy's channel number, and the ask decoded, or `None` for a payload
    this end cannot read, which is a channel to finish with nothing
    before the finish, the wire's could-not-serve.

    Read off the scope's inbox. Ends when the inbox does: the router has
    closed the scope, which is the proxy gone. A frame in the inbox that
    is not a channel request is skipped (nothing else arrives there), and
    the decoder is the scope's own, because each scope's asks are its own
    type. Asks that are not read are asks nobody answers, and each one
    waiting holds back the proxy's next.

    `close`, or leaving an `async for`, lets go of the inbox: what the
    Rust's drop does. Nothing is sent: an ask is not cancelled by its
    reader, and the proxy's asks from then on go unanswered."""

    __slots__ = ("_receiver", "_decode")

    def __init__(self, receiver: Receiver[bytes], decode: Callable[[bytes], A | None]) -> None:
        self._receiver: Receiver[bytes] | None = receiver
        self._decode = decode

    async def recv(self) -> tuple[int, A | None] | None:
        """The next ask and the channel it came on, or `None` once the
        scope is gone."""
        while True:
            receiver = self._receiver
            if receiver is None:
                return None
            data = await receiver.recv()
            if data is None:
                self._receiver = None
                return None
            try:
                frame = server_frame.decode(data)
            except FrameError:
                continue
            if isinstance(frame, server_frame.ChannelRequest):
                try:
                    ask = self._decode(frame.payload)
                except Exception:
                    ask = None
                return frame.channel, ask

    def close(self) -> None:
        """Read nothing more: the scope's inbox is let go of."""
        receiver, self._receiver = self._receiver, None
        if receiver is not None:
            receiver.close()

    def __aiter__(self) -> AsyncIterator[tuple[int, A | None]]:
        return self._iterate()

    async def _iterate(self) -> AsyncIterator[tuple[int, A | None]]:
        """Reading to the end; leaving the loop early closes it."""
        try:
            while True:
                ask = await self.recv()
                if ask is None:
                    return
                yield ask
        finally:
            self.close()
