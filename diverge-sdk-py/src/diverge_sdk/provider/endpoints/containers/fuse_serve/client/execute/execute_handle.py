"""The container FUSE serve scope, held: asks one at a time, the tree,
and the cancel."""

from __future__ import annotations

from types import TracebackType

from diverge_sdk.container_proxy.outside.endpoints.fuse.mount.server import channel_request as mount
from diverge_sdk.wire.client.channel import Channel
from diverge_sdk.wire.client.handle import Handle
from diverge_sdk.wire.client.scope import Scope
from diverge_sdk.wire.frame import server as server_frame
from diverge_sdk.wire.frame.error import FrameError

from .. import channel_request
from .error import AskError

__all__ = ["ExecuteHandle"]


class ExecuteHandle:
    """A served container, as the caller holds it: every `ask` is one
    channel, one answer, and `cancel` is the end.

    Where the Rust's handle is dropped, this is `close`d (or left by an
    `async with`): the scope is let go of, which sends its cancel where
    it has not finished, without waiting for the finish. `cancel` sends
    the same and waits for it. Nothing happens on its own: a handle
    neither cancelled nor closed keeps the scope open."""

    __slots__ = ("_handle", "_scope")

    def __init__(self, handle: Handle, scope: Scope) -> None:
        self._handle = handle
        self._scope = scope
        # The provider opens no channel on a serve: nothing is read there.
        scope.request_receiver.close()

    @property
    def scope(self) -> int:
        """The scope's number, for a caller that keeps its own books."""
        return self._scope.scope

    async def ask(self, ask: mount.Frame) -> bytes:
        """One ask, and its one answer: the bytes of the provider's channel
        response, which are that ask's own frame (a `stat`, a `read`, a
        `list` or an `ack` of `shared.containers.fuse`) for the caller to
        decode, or to relay as they are. A bridge relays them as they
        are. Every path in an ask is relative to the subtree the request
        named.

        Asks may be in flight at once: each is its own channel, and the
        provider answers each on its own task."""
        try:
            payload = channel_request.encode(channel_request.Ask(ask=ask))
        except Exception as cause:
            raise AskError("encode") from cause
        try:
            channel = await self._handle.send_channel_request(self._scope.scope, payload)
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
        """The tree of the subtree as the container holds it, and then its
        changes: the filetree channel, opened, whose responses are
        `server.channel_response.filetree` frames (one snapshot, then one
        per change, the FUSE serve's own and the program's alike) for as
        long as the scope lives, and whose finish comes with the scope's.
        Any number may be open at once."""
        try:
            payload = channel_request.encode("filetree")
        except Exception as cause:
            raise AskError("encode") from cause
        try:
            return await self._handle.send_channel_request(self._scope.scope, payload)
        except Exception as cause:
            raise AskError("send") from cause

    async def cancel(self) -> None:
        """Cancel the serve: the cancel goes out, and this waits for the
        scope's finish (the provider's, after the asks still in flight
        are answered) or the connection's end. Nothing is answered on the
        cancel's own channel."""
        try:
            channel = await self._handle.send_channel_request(self._scope.scope, channel_request.encode("cancel"))
            channel.response_receiver.disarm()
        except Exception:
            # The scope, or the connection, is gone already: its end is
            # read below.
            pass
        try:
            while True:
                data = await self._scope.response_receiver.recv()
                if data is None:
                    return
                try:
                    if isinstance(server_frame.decode(data), server_frame.ResponseFinish):
                        return
                except FrameError:
                    continue
        finally:
            self._scope.response_receiver.close()

    def close(self) -> None:
        """Let go of the scope, as the Rust's drop does: its cancel is
        sent where it has not finished, and nothing is waited for."""
        self._scope.response_receiver.close()

    async def __aenter__(self) -> ExecuteHandle:
        return self

    async def __aexit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        traceback: TracebackType | None,
    ) -> None:
        self.close()
