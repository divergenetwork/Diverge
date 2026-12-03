"""A channel this end opened, read as the stream of what answers it."""

from __future__ import annotations

from collections.abc import AsyncIterator
from typing import TYPE_CHECKING

from .answer import Frame, answer
from .channel import Channel

if TYPE_CHECKING:
    from .scope_handle import ScopeHandle

__all__ = ["Answers", "Unfinished"]


class Unfinished(Exception):
    """The channel closed without its finish: whatever was being sent did
    not all arrive."""

    def __init__(self) -> None:
        super().__init__("the channel closed without its finish")


class Answers:
    """The payloads a client sends back on one server-opened channel, in
    order, until its finish. Every item is one response's payload. The
    stream ends at the finish; a receiver that ends without one (the
    connection or the scope went first) raises `Unfinished` once and
    ends, so a reader can tell content that is whole from content that
    stopped."""

    __slots__ = ("_first", "_channel")

    def __init__(self, first: bytes | None, channel: Channel) -> None:
        self._first = first
        self._channel: Channel | None = channel

    @staticmethod
    async def open(scope: ScopeHandle, payload: bytes) -> Answers:
        """Open the channel `payload` asks for; the stream is its answers."""
        return Answers(None, await scope.send_channel_request(payload))

    @staticmethod
    async def first(scope: ScopeHandle, payload: bytes) -> Answers | None:
        """Open the channel and wait for its first answer: `None` for a
        finish before any (the wire's could-not-serve) or a client that
        is gone; otherwise the stream, that first answer at its front."""
        channel = await scope.send_channel_request(payload)
        while True:
            data = await channel.response_receiver.recv()
            if data is None:
                return None
            read = answer(data)
            if isinstance(read, Frame):
                return Answers(read.payload, channel)
            if read == "finish":
                return None

    async def recv(self) -> bytes | None:
        """The next payload; `None` at the finish; `Unfinished` raised,
        once, for a channel that ended without one."""
        first = self._first
        if first is not None:
            self._first = None
            return first
        while True:
            channel = self._channel
            if channel is None:
                return None
            data = await channel.response_receiver.recv()
            if data is None:
                self._channel = None
                raise Unfinished()
            read = answer(data)
            if isinstance(read, Frame):
                return read.payload
            if read == "finish":
                self._channel = None
                return None

    def __aiter__(self) -> AsyncIterator[bytes]:
        return self._iterate()

    async def _iterate(self) -> AsyncIterator[bytes]:
        while True:
            payload = await self.recv()
            if payload is None:
                return
            yield payload

    async def discard(self) -> None:
        """Take every answer still to come and keep none of it, to the
        channel's finish: see `Channel.discard` for the rules."""
        self._first = None
        channel, self._channel = self._channel, None
        if channel is not None:
            await channel.discard()
