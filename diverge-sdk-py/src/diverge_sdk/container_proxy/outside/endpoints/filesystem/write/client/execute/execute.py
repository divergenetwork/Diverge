"""Opening the scope, streaming the content, and hearing the answer."""

from __future__ import annotations

import asyncio
from collections.abc import AsyncIterable, Iterable
from typing import TypeAlias

from diverge_sdk import CHUNK_SIZE
from diverge_sdk.container_proxy.outside.client import _opening
from diverge_sdk.shared import error as shared_error
from diverge_sdk.wire.client.handle import Handle, SendError
from diverge_sdk.wire.client.scope import Scope
from diverge_sdk.wire.frame import server as server_frame
from diverge_sdk.wire.frame.error import FrameError

from ...server.response import frame as response
from ..channel_response.content import frame as content
from ..request import frame as request
from .error import ExecuteError

__all__ = ["Content", "execute"]

Content: TypeAlias = AsyncIterable[bytes | content.ErrorVariant] | Iterable[bytes | content.ErrorVariant]
"""The content of a write: pieces of the file, in order, or an error in
place of the rest, the Rust's stream of `Result<Bytes, Error>`. An
iterable that raises partway is that error too, its words the raised
exception's."""


async def execute(handle: Handle, path: list[str], source: Content) -> None:
    """Write `source` to the file at `path`, as components from the
    container's root, and wait for the proxy to say it landed.

    The content travels on a channel the PROXY opens (only a responder
    can finish a channel), so this waits for that channel, answers it
    with the content in pieces of at most `CHUNK_SIZE`, finishes it, and
    then reads the scope's answer: `"written"` returns; an error is
    `refused`, the proxy's own words. A proxy that answers before asking
    for the content (a missing parent, a destination it cannot replace)
    is read the same way, and the content is not sent. The rules:

    1. The content is sent while the answer is listened for: a proxy
       that fails the write mid-way answers at once, and that answer is
       the outcome the sending stops at.
    2. A second channel the proxy opens on the scope is one this end
       cannot serve, and is finished with nothing before the finish.
    3. A piece of the content that is an error (or the content raising)
       is the write abandoned: the error goes to the proxy as the content
       channel's own, the channel finishes, and this raises `content`
       without waiting for the proxy, which discards what it wrote."""
    try:
        scope = await _opening.open(handle, lambda: request.encode(request.Frame(path=path)))
    except _opening.Failure as failure:
        raise ExecuteError("send" if failure.kind == "send" else "request") from failure.__cause__
    loop = asyncio.get_running_loop()
    # The one answer, whenever it comes: listened for from the start.
    answered: asyncio.Task[bytes | None] = loop.create_task(scope.response_receiver.recv())
    sending: asyncio.Task[None] | None = None
    try:
        channel = await _content_channel(scope, answered)
        if channel is None:
            return _read(answered.result())
        # Rule 1.
        sending = loop.create_task(_send(handle, scope.scope, channel, source))
        await asyncio.wait((sending, answered), return_when=asyncio.FIRST_COMPLETED)
        if sending.done():
            sending.result()
        else:
            return _read(answered.result())
        # Rule 2.
        while (data := scope.request_receiver.try_recv()) is not None:
            stray = _channel_of(data)
            if stray is not None:
                try:
                    await handle.send_channel_response_finish(scope.scope, stray)
                except SendError:
                    pass
        return _read(await answered)
    finally:
        for task in (sending, answered):
            if task is not None and not task.done():
                task.cancel()
        scope.request_receiver.close()
        # Heard, the answer leaves nothing but the finish, taken and let
        # go of; unheard, the write is given up and its cancel goes.
        if answered.done() and not answered.cancelled():
            scope.response_receiver.disarm()
        else:
            scope.response_receiver.close()


def _read(data: bytes | None) -> None:
    """The scope's answer: the file landed, or why not."""
    try:
        payload = _opening.answer(data)
    except _opening.Failure as failure:
        raise ExecuteError(failure.kind) from failure.__cause__
    try:
        frame = response.decode(payload)
    except Exception as cause:
        raise ExecuteError("response") from cause
    if isinstance(frame, response.ErrorVariant):
        raise ExecuteError("refused", frame.error)


def _channel_of(data: bytes) -> int | None:
    """The number of the channel a channel request opened; `None` for
    anything else."""
    try:
        frame = server_frame.decode(data)
    except FrameError:
        return None
    return frame.channel if isinstance(frame, server_frame.ChannelRequest) else None


async def _content_channel(scope: Scope, answered: asyncio.Task[bytes | None]) -> int | None:
    """The proxy's content channel, or `None` where its answer came
    first. The ask carries nothing: the scope is the write."""
    while True:
        asked = asyncio.get_running_loop().create_task(scope.request_receiver.recv())
        try:
            await asyncio.wait((asked, answered), return_when=asyncio.FIRST_COMPLETED)
        finally:
            if not asked.done():
                asked.cancel()
        if asked.done() and not asked.cancelled():
            data = asked.result()
            if data is None:
                raise ExecuteError("closed")
            channel = _channel_of(data)
            if channel is not None:
                return channel
            continue
        return None


async def _send(handle: Handle, scope: int, channel: int, source: Content) -> None:
    """The content, in pieces of at most `CHUNK_SIZE`, and the channel's
    finish; or the content's error as the channel's own."""
    try:
        if isinstance(source, AsyncIterable):
            async for piece in source:
                await _piece(handle, scope, channel, piece)
        else:
            for piece in source:
                await _piece(handle, scope, channel, piece)
    except ExecuteError:
        raise
    except Exception as error:
        await _abandon(handle, scope, channel, str(error))
    try:
        await handle.send_channel_response_finish(scope, channel)
    except SendError as cause:
        raise ExecuteError("send") from cause


async def _piece(handle: Handle, scope: int, channel: int, piece: bytes | content.ErrorVariant) -> None:
    """One piece: its bodies, each at most `CHUNK_SIZE`; or an error, the
    write abandoned. An empty piece is no frame: there is nothing of it
    to send."""
    if isinstance(piece, content.ErrorVariant):
        await _abandon(handle, scope, channel, piece.error)
        return
    for at in range(0, len(piece), CHUNK_SIZE):
        try:
            await handle.send_channel_response(scope, channel, content.encode(content.Body(body=piece[at : at + CHUNK_SIZE])))
        except SendError as cause:
            raise ExecuteError("send") from cause


async def _abandon(handle: Handle, scope: int, channel: int, error: shared_error.Error) -> None:
    """The content's error as the channel's own, the channel's finish,
    and the `content` error: rule 3."""
    try:
        await handle.send_channel_response(scope, channel, content.encode(content.ErrorVariant(error=error)))
    except Exception:
        pass
    try:
        await handle.send_channel_response_finish(scope, channel)
    except Exception:
        pass
    raise ExecuteError("content", error)
