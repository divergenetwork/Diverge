"""Answering on a listen, and ending it."""

from __future__ import annotations

import asyncio
from typing import Literal

from diverge_sdk.daemon.client.cancel import Cancel
from diverge_sdk.daemon.endpoints.requests.id import RequestId
from diverge_sdk.shared.containers._content import ContentBlocks
from diverge_sdk.wire.client.handle import Handle
from diverge_sdk.wire.frame import server as server_frame
from diverge_sdk.wire.frame.error import FrameError

from ...server import channel_response
from .. import channel_request

__all__ = ["Responder", "RespondError", "RespondErrorKind"]

RespondErrorKind = Literal["request", "send", "closed", "frame", "unanswered", "response"]
"""Why an answer was not put, or its delivery not read."""

_RESPOND: dict[RespondErrorKind, str] = {
    "request": "the answer did not serialize",
    "send": "the answer never went out",
    "closed": "the connection ended before the answer's delivery was said",
    "frame": "the answer's delivery did not decode",
    "unanswered": "the daemon finished the answer's channel without saying whether it was delivered",
    "response": "the answer's delivery did not parse",
}


class RespondError(Exception):
    """An answer that was not put, or whose delivery was not read: the
    answer would not serialize (`request`); the channel could not be
    opened (`send`, a `SendError` its cause); the connection ended before
    the daemon answered (`closed`); the daemon's frame did not decode
    (`frame`); the channel finished with nothing before it
    (`unanswered`); or the delivery did not decode (`response`). None of
    these says the answer was not taken: only a `channel_response.Frame`
    says that."""

    kind: RespondErrorKind
    """Which."""

    def __init__(self, kind: RespondErrorKind) -> None:
        super().__init__(_RESPOND[kind])
        self.kind = kind


class Responder:
    """What a listener does on its open listen: answer a request, and stop
    listening. Shared freely; every answer is a channel of its own, so
    several may be given at once."""

    __slots__ = ("_handle", "_cancel")

    def __init__(self, handle: Handle, cancel: Cancel) -> None:
        self._handle = handle
        self._cancel = cancel

    async def respond(self, id: RequestId, response: ContentBlocks) -> channel_response.Frame:  # noqa: A002 - the Rust's name
        """Answer the request `id` with `response`: whether the daemon took
        the answer as the request's. `not_delivered` is an answer like the
        other: the request was answered or withdrawn first, or is none
        this listener was sent. The failure to put it, or to read its
        delivery, is the `RespondError` of its kind."""
        try:
            payload = channel_request.encode(
                channel_request.RespondVariant(respond=channel_request.Respond(id=id, response=response))
            )
        except Exception as cause:
            raise RespondError("request") from cause
        try:
            channel = await self._handle.send_channel_request(self._cancel.scope, payload)
        except Exception as cause:
            raise RespondError("send") from cause
        receiver = channel.response_receiver
        try:
            data = await receiver.recv()
        except asyncio.CancelledError:
            receiver.close()
            raise
        # The delivery is all that is read; the finish after it is not.
        receiver.disarm()
        if data is None:
            raise RespondError("closed")
        try:
            frame = server_frame.decode(data)
        except FrameError as cause:
            raise RespondError("frame") from cause
        if not isinstance(frame, server_frame.ChannelResponse):
            raise RespondError("unanswered")
        try:
            return channel_response.decode(frame.payload)
        except Exception as cause:
            raise RespondError("response") from cause

    async def cancel(self) -> None:
        """Stop listening: the scope finishes, which ends the stream. A
        connection gone is the `SendError` it is."""
        await self._cancel.cancel()
