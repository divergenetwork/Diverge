"""An expose run scope, held."""

from __future__ import annotations

from typing import Literal

from diverge_sdk.wire.client.handle import Handle
from diverge_sdk.wire.client.scope import Scope
from diverge_sdk.wire.frame import server as server_frame
from diverge_sdk.wire.frame.error import FrameError

from ...server import channel_request as announced
from .. import channel_request
from .incoming import Incoming

__all__ = ["End", "Exposing"]

End = Literal["finished", "closed"]
"""How an exposure ended: `finished`, the finish came (the cancel was
answered, or the provider ended the exposure); `closed`, the connection
ended before the finish."""


class Exposing:
    """The scope an expose run opened, held for as long as the path is
    exposed: every request the provider forwards, the cancel, and the
    end.

    Letting go cancels: `close` before the scope's finish sends the
    exposure's cancel, as `cancel` does, and the provider ends the
    exposure where it arrives (see `wire.cancel`); the Rust's drop does
    the same.

    The requests are read here: `next` is the only reader of the
    channels the provider opens on the scope, one per request, and a
    holder that stops calling it leaves the provider's requests waiting,
    each caller's connection with them, until the scope ends."""

    __slots__ = ("_handle", "_scope")

    def __init__(self, handle: Handle, scope: Scope) -> None:
        self._handle = handle
        self._scope = scope

    @property
    def scope(self) -> int:
        """The scope's number."""
        return self._scope.scope

    async def next(self) -> Incoming | None:
        """The next request the provider forwards, or `None` once the
        scope's request stream has ended: the scope finished, or the
        connection went. A channel the provider opens whose payload does
        not decode is finished with no response, which declines it, and
        the next is read."""
        while True:
            data = await self._scope.request_receiver.recv()
            if data is None:
                return None
            try:
                frame = server_frame.decode(data)
            except FrameError:
                continue
            if not isinstance(frame, server_frame.ChannelRequest):
                continue
            try:
                head = announced.decode(frame.payload)
            except Exception:
                try:
                    await self._handle.send_channel_response_finish(self._scope.scope, frame.channel)
                except Exception:
                    pass
                continue
            return Incoming(self._handle, self._scope.scope, frame.channel, head)

    def __aiter__(self) -> Exposing:
        return self

    async def __anext__(self) -> Incoming:
        incoming = await self.next()
        if incoming is None:
            raise StopAsyncIteration
        return incoming

    async def cancel(self) -> None:
        """Cancel the exposure. The channel this opens is answered with a
        bare finish; what follows is the scope's own finish, on `wait`.
        A connection gone is the `SendError` it is."""
        channel = await self._handle.send_channel_request(self._scope.scope, channel_request.encode("cancel"))
        channel.response_receiver.close()

    def close(self) -> None:
        """Let go of the exposure: where the scope has not finished, its
        cancel is sent (see `wire.cancel`)."""
        self._scope.request_receiver.close()
        self._scope.response_receiver.close()

    async def wait(self) -> End:
        """The exposure's end: the finish, after the cancel, or the
        connection going first."""
        while True:
            data = await self._scope.response_receiver.recv()
            if data is None:
                return "closed"
            try:
                frame = server_frame.decode(data)
            except FrameError:
                return "closed"
            if isinstance(frame, server_frame.ResponseFinish):
                return "finished"
