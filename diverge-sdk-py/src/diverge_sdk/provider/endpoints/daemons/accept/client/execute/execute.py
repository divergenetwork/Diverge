"""Accepting connections from other daemons, through the provider."""

from __future__ import annotations

import asyncio
from collections.abc import AsyncIterable, AsyncIterator, Coroutine
from typing import Any

from diverge_sdk.provider.client.acceptor import Acceptor
from diverge_sdk.shared.containers.daemon.request.daemon import Daemon
from diverge_sdk.shared.daemons import client as daemons_client
from diverge_sdk.shared.daemons import server as daemons_server
from diverge_sdk.shared.daemons.connection import Connection
from diverge_sdk.wire.client.handle import Handle
from diverge_sdk.wire.credit import Receiver
from diverge_sdk.wire.frame import server as server_frame
from diverge_sdk.wire.frame.error import FrameError

from diverge_sdk.provider.endpoints._one_shot import ExecuteError
from ...server import channel_request as announced
from ...server import response
from .. import channel_request, request
from .accepting import Accepting

__all__ = ["ExecuteError", "execute"]

_running: set[asyncio.Task[None]] = set()
"""The tasks answering announcements and carrying connections, held so
that none is collected while it runs."""


def _spawn(work: Coroutine[Any, Any, None]) -> None:
    task = asyncio.get_running_loop().create_task(work)
    _running.add(task)
    task.add_done_callback(_running.discard)


async def execute(handle: Handle, acceptor: Acceptor) -> Accepting:
    """Accept connections from other daemons through the provider, each
    handed to `acceptor`.

    The request goes out and the scope's first frame decides: the
    identity the daemon accepts under, a refusal, or a failure, each a
    kind of `ExecuteError` (`send`, `closed`, `frame`, `unanswered`,
    `misrouted`, `response`; `provider` carrying the provider's error as
    `refusal`; `already_open`, `unsupported`). On the identity, the
    provider's announcements (one channel per connection) are answered
    on their own from then on, each by asking `acceptor` for it:

    1. **Declined.** `None` back finishes the provider's half with
       nothing: the connector is refused.
    2. **Taken.** Otherwise the daemon's own half opens, quoting the
       connection's id. What arrives on it (everything the connector
       sends) goes to the acceptor in order; what the acceptor sends goes
       out on the provider's half in order.
    3. **Hung up.** The acceptor's messages ending, or the connector's
       half ending, finishes the provider's half.
    4. **Unreadable.** An announcement whose payload does not decode is
       finished with nothing."""
    try:
        scope = await handle.send_request(request.encode())
    except Exception as cause:
        raise ExecuteError("send") from cause
    data = await scope.response_receiver.recv()
    if data is None:
        raise ExecuteError("closed")
    try:
        envelope = server_frame.decode(data)
    except FrameError as cause:
        scope.response_receiver.close()
        raise ExecuteError("frame") from cause
    if isinstance(envelope, server_frame.ResponseFinish):
        raise ExecuteError("unanswered")
    if not isinstance(envelope, server_frame.Response):
        scope.response_receiver.close()
        raise ExecuteError("misrouted")
    try:
        frame = response.decode(envelope.payload)
    except Exception as cause:
        scope.response_receiver.close()
        raise ExecuteError("response") from cause
    if isinstance(frame, response.ErrorVariant):
        raise ExecuteError("provider", frame.error)
    if not isinstance(frame, response.AcceptingVariant):
        raise ExecuteError(frame)
    _spawn(_announcements(scope.request_receiver, handle, scope.scope, acceptor))
    return Accepting(frame.accepting.identity, handle, scope.scope, scope.response_receiver)


async def _announcements(requests: Receiver[bytes], handle: Handle, scope: int, acceptor: Acceptor) -> None:
    """Every announcement on the scope, each answered on its own."""
    while True:
        data = await requests.recv()
        if data is None:
            return
        try:
            frame = server_frame.decode(data)
        except FrameError:
            continue
        if not isinstance(frame, server_frame.ChannelRequest):
            continue
        try:
            connection = announced.decode(frame.payload)
        except Exception:
            _spawn(_finish(handle, scope, frame.channel))
            continue
        _spawn(_connection_answer(handle, scope, frame.channel, connection, acceptor))


async def _finish(handle: Handle, scope: int, channel: int) -> None:
    """The provider's half finished; a failure to send it is nothing: the
    connection is gone."""
    try:
        await handle.send_channel_response_finish(scope, channel)
    except Exception:
        return


_END = object()
"""What ends the connector's queue."""


async def _from_connector(queue: asyncio.Queue[object]) -> AsyncIterator[daemons_client.Owned]:
    """The connector's messages, in order, until its half ends."""
    while True:
        item = await queue.get()
        if not isinstance(item, daemons_client.Owned):
            return
        yield item


async def _forward(own: Receiver[bytes], queue: asyncio.Queue[object]) -> None:
    """The connector's half, into the acceptor: each channel response's
    payload as it is, until the half's finish or anything else."""
    try:
        while True:
            data = await own.recv()
            if data is None:
                return
            try:
                frame = server_frame.decode(data)
            except FrameError:
                return
            if not isinstance(frame, server_frame.ChannelResponse):
                return
            # Unread: after the handshake it is a sealed frame.
            queue.put_nowait(daemons_client.of(frame.payload))
    finally:
        queue.put_nowait(_END)


async def _next(iterator: AsyncIterator[daemons_server.Owned]) -> daemons_server.Owned | None:
    """The acceptor's next message, or `None` at its end."""
    return await anext(iterator, None)


async def _connection_answer(handle: Handle, scope: int, channel: int, connection: Connection, acceptor: Acceptor) -> None:
    """One connection: asked of the acceptor, then carried both ways until
    either ends."""
    queue: asyncio.Queue[object] = asyncio.Queue()
    try:
        from_daemon: AsyncIterable[daemons_server.Owned] | None = await acceptor.accept(connection, _from_connector(queue))
    except Exception:
        from_daemon = None
    if from_daemon is None:
        await _finish(handle, scope, channel)
        return
    try:
        own = await handle.send_channel_request(
            scope, channel_request.encode(channel_request.Connection(connection=Daemon(connection_id=connection.connection_id)))
        )
    except Exception:
        await _finish(handle, scope, channel)
        return
    loop = asyncio.get_running_loop()
    forward = loop.create_task(_forward(own.response_receiver, queue))
    iterator = aiter(from_daemon)
    try:
        while True:
            nxt = loop.create_task(_next(iterator))
            await asyncio.wait([nxt, forward], return_when=asyncio.FIRST_COMPLETED)
            if not nxt.done():
                # The connector's half ended: its finish, or the scope with
                # it. The connection is over.
                nxt.cancel()
                break
            message = nxt.result()
            if message is None:
                break
            try:
                await handle.send_channel_response(scope, channel, message.bytes())
            except Exception:
                break
    finally:
        await _finish(handle, scope, channel)
        await asyncio.gather(forward, return_exceptions=True)
