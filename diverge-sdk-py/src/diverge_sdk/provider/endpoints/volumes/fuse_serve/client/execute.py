"""Performing a FUSE serve: opening it, and asking on it."""

from __future__ import annotations

import asyncio
from typing import Literal, TypeAlias

from diverge_sdk.container_proxy.outside.endpoints.fuse.mount.server import channel_request as mount
from diverge_sdk.shared import error as shared_error
from diverge_sdk.shared.containers.response.volume_mode import VolumeMode
from diverge_sdk.wire.client.channel import Channel
from diverge_sdk.wire.client.handle import Handle
from diverge_sdk.wire.client.scope import Scope
from diverge_sdk.wire.frame import server as server_frame
from diverge_sdk.wire.frame.error import FrameError

from ..server import response
from . import channel_request, request

__all__ = [
    "End",
    "ExecuteError",
    "ExecuteErrorKind",
    "AskError",
    "AskErrorKind",
    "ExecuteHandle",
    "execute",
]

ExecuteErrorKind = Literal[
    "send",
    "request",
    "closed",
    "frame",
    "unanswered",
    "misrouted",
    "response",
    "mounted",
    "fuse_served",
    "held",
    "volume_mode",
    "unsupported",
    "refused",
]
"""Why a FUSE serve was not held."""


class ExecuteError(Exception):
    """A FUSE serve that was not held. `mounted`, `fuse_served`, `held`,
    `volume_mode` (the `VolumeMode` refusal its `refusal`) and
    `unsupported` are the provider's refusals; `refused` is its error,
    the `refusal`. The rest are this end's: the request that would not
    encode or send, the connection gone, a frame it cannot read or
    place, the scope finished with no answer, an answer it cannot
    read."""

    kind: ExecuteErrorKind
    """Which."""
    refusal: VolumeMode | shared_error.Error | None
    """What the refusal carried, where it carried anything."""

    def __init__(self, kind: ExecuteErrorKind, refusal: VolumeMode | shared_error.Error | None = None) -> None:
        super().__init__(f"the volume FUSE serve was not held: {kind}")
        self.kind = kind
        self.refusal = refusal


AskErrorKind = Literal["encode", "send", "unserved", "closed"]
"""Why an ask got no answer."""


class AskError(Exception):
    """An ask with no answer: it would not encode (a path longer than its
    length prefix holds); it would not send (the scope or the connection
    gone); the provider finished its channel with nothing before the
    finish (`unserved`: it could not serve it); or the channel ended
    without its finish (`closed`)."""

    kind: AskErrorKind
    """Which."""

    def __init__(self, kind: AskErrorKind) -> None:
        super().__init__(f"the ask has no answer: {kind}")
        self.kind = kind


End: TypeAlias = Literal["finished", "closed"]
"""How a FUSE serve's scope ended: the provider's finish, after a cancel
or its own error; or the connection, with no finish."""


class ExecuteHandle:
    """A FUSE serve the provider holds: the volume mounted and served for
    as long as the scope is open. Each `ask` opens a channel on the scope
    carrying one FUSE ask, and its answer is the channel's one response,
    raw, for the caller to decode as the ask's own `server.channel_response`
    (or to relay as it is, which is what a bridge does). `filetree` opens
    the tree stream; `cancel` ends the scope and waits for its finish;
    `wait` waits for the scope's end, however it comes. Letting go of the
    handle without a `cancel` leaves the scope open until the connection
    ends: there is no destructor here to send it."""

    __slots__ = ("_handle", "_scope", "_lock", "_end")

    def __init__(self, handle: Handle, scope: Scope) -> None:
        self._handle = handle
        self._scope = scope
        self._lock = asyncio.Lock()
        self._end: End | None = None
        scope.request_receiver.close()

    @property
    def scope(self) -> int:
        """The scope's number."""
        return self._scope.scope

    async def ask(self, ask: mount.Frame) -> bytes:
        """One FUSE ask, answered from the volume: the answer's payload,
        raw."""
        try:
            payload = channel_request.encode(channel_request.Ask(ask=ask))
        except Exception as cause:
            raise AskError("encode") from cause
        return await self.ask_raw(payload)

    async def ask_raw(self, payload: bytes) -> bytes:
        """An ask already encoded, as a bridge relays one: its channel's
        one response, raw. Frames on the channel that are neither its
        response nor its finish are skipped."""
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
            channel.response_receiver.disarm()

    async def filetree(self) -> Channel:
        """Open the volume's tree as served: the channel whose responses
        are `server.channel_response.filetree` frames, a snapshot and then
        every change the serve makes, until the scope ends."""
        try:
            return await self._handle.send_channel_request(self._scope.scope, channel_request.encode("filetree"))
        except Exception as cause:
            raise AskError("send") from cause

    async def cancel(self) -> End:
        """End the serve: the provider lets go of the volume and finishes
        the scope. Waits for that finish, as `wait` does. A scope or a
        connection already gone takes the cancel nowhere."""
        try:
            channel = await self._handle.send_channel_request(self._scope.scope, channel_request.encode("cancel"))
            channel.response_receiver.close()
        except Exception:
            pass
        return await self.wait()

    async def wait(self) -> End:
        """Wait for the scope to end: `finished` at the provider's finish,
        `closed` when the connection went first. Once known, the same
        answer to every caller."""
        async with self._lock:
            if self._end is None:
                self._end = await self._read_end()
            return self._end

    async def _read_end(self) -> End:
        receiver = self._scope.response_receiver
        while True:
            data = await receiver.recv()
            if data is None:
                return "closed"
            try:
                frame = server_frame.decode(data)
            except FrameError:
                return "closed"
            if isinstance(frame, server_frame.ResponseFinish):
                return "finished"


async def execute(handle: Handle, frame: request.Frame) -> ExecuteHandle:
    """Ask the provider to serve a volume, and wait for it to say it does.
    `serving` hands back the `ExecuteHandle`; every other answer is the
    `ExecuteError` of its kind. There is no timeout."""
    try:
        payload = request.encode(frame)
    except Exception as cause:
        raise ExecuteError("request") from cause
    try:
        scope = await handle.send_request(payload)
    except Exception as cause:
        raise ExecuteError("send") from cause
    data = await scope.response_receiver.recv()
    if data is None:
        raise ExecuteError("closed")
    try:
        envelope = server_frame.decode(data)
    except FrameError as cause:
        raise ExecuteError("frame") from cause
    if isinstance(envelope, server_frame.ResponseFinish):
        raise ExecuteError("unanswered")
    if not isinstance(envelope, server_frame.Response):
        raise ExecuteError("misrouted")
    try:
        answer = response.decode(envelope.payload)
    except Exception as cause:
        raise ExecuteError("response") from cause
    if answer == "serving":
        return ExecuteHandle(handle, scope)
    if isinstance(answer, response.VolumeModeVariant):
        raise ExecuteError("volume_mode", answer.volume_mode)
    if isinstance(answer, response.ErrorVariant):
        raise ExecuteError("refused", answer.error)
    raise ExecuteError(answer)
