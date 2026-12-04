"""Performing a write: the request, the content on the provider's
channel, and the answer."""

from __future__ import annotations

import asyncio
from collections.abc import AsyncIterable
from typing import Literal, TypeAlias

from diverge_sdk import CHUNK_SIZE
from diverge_sdk.shared import error as shared_error
from diverge_sdk.wire.client.handle import Handle
from diverge_sdk.wire.client.scope import Scope
from diverge_sdk.wire.frame import server as server_frame
from diverge_sdk.wire.frame.error import FrameError

from ..server import response
from . import channel_response, request

__all__ = ["Content", "ExecuteError", "ExecuteErrorKind", "execute"]

Content: TypeAlias = bytes | AsyncIterable[bytes]
"""A file's content, as a caller supplies it: the whole of it at once,
or pieces as they come, each sent as it arrives, sliced to
`CHUNK_SIZE` where it is larger. An iterable that raises partway is the
content ending in an error: the write is abandoned."""

ExecuteErrorKind = Literal[
    "send",
    "request",
    "content",
    "closed",
    "frame",
    "unanswered",
    "misrouted",
    "response",
    "mounted",
    "fuse_served",
    "held",
    "unsupported",
    "refused",
    "source",
]
"""Why a write did not land, or was not answered."""


class ExecuteError(Exception):
    """A write that did not happen, or was not answered. `refused` is the
    provider's own answer, its error the `refusal`; `mounted`,
    `fuse_served`, `held` and `unsupported` are its refusals, nothing
    written; `source` is the content ending in an error before it was
    all sent (the error sent to the provider is the `refusal`), and the
    provider discards what it wrote. The rest are this end's: the request
    that would not encode (`request`), a content frame that would not
    (`content`), a frame that would not send (`send`), the connection
    gone (`closed`), a frame this end cannot read or place (`frame`,
    `misrouted`), the scope finished with no answer (`unanswered`), an
    answer it cannot read (`response`)."""

    kind: ExecuteErrorKind
    """Which."""
    refusal: shared_error.Error | None
    """The provider's error, for `refused`; the content's, for
    `source`."""

    def __init__(self, kind: ExecuteErrorKind, refusal: shared_error.Error | None = None) -> None:
        super().__init__(f"the volume write did not land: {kind}")
        self.kind = kind
        self.refusal = refusal


async def execute(handle: Handle, frame: request.Frame, content: Content) -> None:
    """Write `content` to the file the request names, in the volume it
    names, and wait for the provider to say it landed.

    The content travels on a channel the PROVIDER opens (only a
    responder can finish a channel), so this waits for that channel,
    answers it with the content in pieces of at most `CHUNK_SIZE`,
    finishes it, and then reads the scope's answer: `written` returns;
    anything else is the `ExecuteError` of its kind. A provider that
    answers before asking for the content (a volume it cannot find, one
    that something holds, a parent that is not a directory) is read the
    same way, and the content is not sent. A second channel the provider
    opens on the scope is one this end cannot serve, and is finished
    with nothing before the finish.

    Content that raises partway is the write abandoned: the error goes
    to the provider as the content channel's own, the channel finishes,
    and this raises `source` without waiting for the provider. Anything
    that ends this before the answer (an error, the awaiting task
    cancelled) lets go of the scope, which sends the write's cancel."""
    try:
        payload = request.encode(frame)
    except Exception as cause:
        raise ExecuteError("request") from cause
    try:
        scope = await handle.send_request(payload)
    except Exception as cause:
        raise ExecuteError("send") from cause
    answered = False
    try:
        await _exchange(handle, scope, content)
        answered = True
    finally:
        scope.request_receiver.close()
        if answered:
            scope.response_receiver.disarm()
        else:
            scope.response_receiver.close()


async def _exchange(handle: Handle, scope: Scope, content: Content) -> None:
    """Wait for the content channel or the answer; stream the content
    while watching for an early answer; then read the answer. Each
    receiver's pending read is kept until it finishes, so no frame is
    lost to the race."""
    loop = asyncio.get_running_loop()
    answers = loop.create_task(scope.response_receiver.recv())
    asks: asyncio.Task[bytes | None] | None = None
    sending: asyncio.Task[None] | None = None
    try:
        channel: int | None = None
        while channel is None:
            asks = loop.create_task(scope.request_receiver.recv())
            await asyncio.wait((asks, answers), return_when=asyncio.FIRST_COMPLETED)
            if answers.done():
                return _answer(answers.result())
            data = asks.result()
            asks = None
            if data is None:
                raise ExecuteError("closed")
            try:
                opened = server_frame.decode(data)
            except FrameError:
                continue
            if isinstance(opened, server_frame.ChannelRequest):
                channel = opened.channel
        sending = loop.create_task(_send(handle, scope.scope, channel, content))
        await asyncio.wait((sending, answers), return_when=asyncio.FIRST_COMPLETED)
        if answers.done() and not sending.done():
            return _answer(answers.result())
        sending.result()
        await _strays(handle, scope)
        return _answer(await answers)
    finally:
        for pending in (asks, sending, answers):
            if pending is not None and not pending.done():
                pending.cancel()


async def _strays(handle: Handle, scope: Scope) -> None:
    """Every further channel the provider opened, finished with nothing
    before the finish: this end serves one content channel."""
    while True:
        data = scope.request_receiver.try_recv()
        if data is None:
            return
        try:
            stray = server_frame.decode(data)
        except FrameError:
            continue
        if isinstance(stray, server_frame.ChannelRequest):
            try:
                await handle.send_channel_response_finish(scope.scope, stray.channel)
            except Exception:
                return


async def _send(handle: Handle, scope: int, channel: int, content: Content) -> None:
    """The content, in pieces of at most `CHUNK_SIZE`, and the channel's
    finish; or the content's error as the channel's own."""
    try:
        if isinstance(content, bytes):
            await _pieces(handle, scope, channel, content)
        else:
            async for piece in content:
                await _pieces(handle, scope, channel, piece)
    except ExecuteError:
        raise
    except Exception as error:
        refusal: shared_error.Error = str(error)
        try:
            await handle.send_channel_response(
                scope, channel, channel_response.encode(channel_response.ErrorVariant(error=refusal))
            )
            await handle.send_channel_response_finish(scope, channel)
        except Exception:
            pass
        raise ExecuteError("source", refusal) from error
    try:
        await handle.send_channel_response_finish(scope, channel)
    except Exception as cause:
        raise ExecuteError("send") from cause


async def _pieces(handle: Handle, scope: int, channel: int, piece: bytes) -> None:
    """One piece, sliced to `CHUNK_SIZE`, as bodies."""
    for at in range(0, len(piece), CHUNK_SIZE):
        try:
            payload = channel_response.encode(channel_response.Body(body=piece[at : at + CHUNK_SIZE]))
        except Exception as cause:
            raise ExecuteError("content") from cause
        try:
            await handle.send_channel_response(scope, channel, payload)
        except Exception as cause:
            raise ExecuteError("send") from cause


def _answer(data: bytes | None) -> None:
    """The scope's answer: the file landed, or why not."""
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
        frame = response.decode(envelope.payload)
    except Exception as cause:
        raise ExecuteError("response") from cause
    if frame == "written":
        return
    if isinstance(frame, response.ErrorVariant):
        raise ExecuteError("refused", frame.error)
    raise ExecuteError(frame)
