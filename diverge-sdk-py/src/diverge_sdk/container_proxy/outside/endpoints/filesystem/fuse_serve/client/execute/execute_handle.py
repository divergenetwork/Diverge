"""The FUSE serve scope, held: asks one at a time, the tree, and the
cancel."""

from __future__ import annotations

import asyncio

from diverge_sdk.container_proxy.outside.endpoints.fuse.mount.server.channel_request import frame as mount
from diverge_sdk.wire.client.channel import Channel
from diverge_sdk.wire.client.handle import Handle
from diverge_sdk.wire.credit import Receiver
from diverge_sdk.wire.frame import server as server_frame
from diverge_sdk.wire.frame.error import FrameError

from ..channel_request import frame as channel_request
from .error import AskError

__all__ = ["ExecuteHandle"]


class ExecuteHandle:
    """A served subtree, as the server holds it: every `ask` is one
    channel, one answer, and `cancel` is the end.

    One handle serves a relay that answers asks on tasks of its own and
    cancels the scope from the loop that heard the cancel: the scope's
    own stream, which carries nothing after the serving but the finish,
    is kept behind a lock for the cancel to read."""

    __slots__ = ("_handle", "_scope", "_finish", "_lock")

    def __init__(self, handle: Handle, scope: int, finish: Receiver[bytes]) -> None:
        self._handle = handle
        self._scope = scope
        self._finish = finish
        """The scope's main stream after the serving: quiet until the
        finish that answers the cancel, or the connection's end."""
        self._lock = asyncio.Lock()

    @property
    def scope(self) -> int:
        """The scope's number, as this end minted it."""
        return self._scope

    async def ask(self, ask: mount.Frame) -> bytes:
        """One ask, and its one answer: the bytes of the proxy's channel
        response, which are that ask's own frame (a `stat`, a `read`, a
        `list` or an `ack` of `shared.containers.fuse`) for the server to
        decode, or to relay as they are. Every path in an ask is relative
        to the subtree.

        Asks may be in flight at once: each is its own channel, and the
        proxy answers each on its own task."""
        try:
            payload = channel_request.encode(channel_request.Ask(ask=ask))
        except Exception as cause:
            raise AskError("encode") from cause
        return await self.relay(payload)

    async def relay(self, ask: bytes) -> bytes:
        """One ask as it arrived from elsewhere, and its one answer as it
        comes: `ask` is the payload of a FUSE serve channel request (an
        ask of a `containers.fuse_serve` scope, tag and all) sent to the
        proxy unread, and the bytes back are the proxy's channel response,
        unread. What a provider does for every ask of a container FUSE
        serve."""
        try:
            channel = await self._handle.send_channel_request(self._scope, ask)
        except Exception as cause:
            raise AskError("send") from cause
        try:
            while True:
                data = await channel.response_receiver.recv()
                if data is None:
                    raise AskError("closed")
                try:
                    frame = server_frame.decode(data)
                except FrameError:
                    continue
                if isinstance(frame, server_frame.ChannelResponse):
                    return frame.payload
                if isinstance(frame, server_frame.ChannelResponseFinish):
                    raise AskError("unserved")
        finally:
            # One answer is all the channel carries; its finish is taken
            # and let go of.
            channel.response_receiver.disarm()

    async def filetree(self) -> Channel:
        """The tree of the subtree as the container holds it, and then
        every change in it: the filetree channel, opened, whose responses
        are `server.channel_response.filetree` frames (one snapshot, then
        one per change) for as long as the scope lives, and whose finish
        comes with the scope's. Any number may be open at once."""
        try:
            return await self._handle.send_channel_request(self._scope, channel_request.encode("filetree"))
        except Exception as cause:
            raise AskError("send") from cause

    async def cancel(self) -> None:
        """Cancel the serve: the cancel goes out, and this waits for the
        scope's finish (the proxy's, after the asks still in flight are
        answered and every filetree channel is finished) or the
        connection's end. Nothing is answered on the cancel's own
        channel. A second cancel waits for the same finish."""
        try:
            channel = await self._handle.send_channel_request(self._scope, channel_request.encode("cancel"))
            channel.response_receiver.disarm()
        except Exception:
            # The scope, or the connection, is gone already: its end is
            # read below.
            pass
        async with self._lock:
            while True:
                data = await self._finish.recv()
                if data is None:
                    return
                try:
                    if isinstance(server_frame.decode(data), server_frame.ResponseFinish):
                        return
                except FrameError:
                    continue
