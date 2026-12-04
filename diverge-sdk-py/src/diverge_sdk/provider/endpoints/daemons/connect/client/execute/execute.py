"""Connecting to another daemon, through the provider."""

from __future__ import annotations

import asyncio
from collections.abc import AsyncIterator, Coroutine
from ipaddress import IPv4Address
from typing import Any

from diverge_sdk.provider.endpoints._one_shot import ExecuteError
from diverge_sdk.wire.client.handle import Handle
from diverge_sdk.wire.client.socket_handle import SocketHandle
from diverge_sdk.wire.connection import Connection
from diverge_sdk.wire.credit import Receiver
from diverge_sdk.wire.frame import server as server_frame
from diverge_sdk.wire.frame.error import FrameError
from diverge_sdk.wire.handshake import Authenticator, connect

from ...server import response
from .. import request
from .connected import Connected

__all__ = ["ExecuteError", "execute"]

_running: set[asyncio.Task[None]] = set()
"""The relaying tasks, held so that none is collected while it runs."""


def _spawn(work: Coroutine[Any, Any, None]) -> None:
    task = asyncio.get_running_loop().create_task(work)
    _running.add(task)
    task.add_done_callback(_running.discard)


class _Outgoing:
    """Where the relayed connection's client frames go: a queue the
    provider's channel is answered from, and its close the hang-up."""

    __slots__ = ("_queue", "_responses", "_closed")

    def __init__(self, queue: asyncio.Queue[bytes | None], responses: Receiver[bytes]) -> None:
        self._queue = queue
        self._responses = responses
        self._closed = False

    def send(self, data: bytes) -> None:
        if self._closed:
            raise ConnectionError("the connection is closed")
        self._queue.put_nowait(data)

    def close(self) -> None:
        # Hanging up: the frames channel finished, and the scope let go
        # of, which sends its cancel.
        if not self._closed:
            self._closed = True
            self._queue.put_nowait(None)
            self._responses.close()


async def execute(handle: Handle, frame: request.Frame, authenticator: Authenticator) -> Connected:
    """Connect to the daemon `frame` names, through the provider: a daemon
    connection, over a scope.

    The request goes out and the main stream's first frame decides: the
    connection open, the provider's error, or a finish with nothing
    before it, each failure a kind of `ExecuteError` (`request`, `send`,
    `closed`, `frame`, `unanswered`, `misrouted`, `response`; `provider`
    carrying the provider's error as `refusal`; `unsupported`;
    `handshake`). Then the connection is a local `Connection` of this
    end's, split into a router and a handle as a socket's would be:
    every response after the first is a server frame of the acceptor's,
    fed to the router; every client frame the handle writes is a channel
    response on the one channel the provider opens, the first of which
    is waited for. Before the split, the connection's handshake is made
    as its connector, this end's token presented and the acceptor's
    verified, both through `authenticator`; the acceptor's address is
    not known here, so it is judged as the unspecified address. The
    handle speaks the daemon protocol, its cancels
    `daemon.endpoints.cancels`."""
    from diverge_sdk.daemon.endpoints import cancels

    try:
        payload = request.encode(frame)
    except Exception as cause:
        raise ExecuteError("request") from cause
    try:
        scope = await handle.send_request(payload)
    except Exception as cause:
        raise ExecuteError("send") from cause

    def fail(kind: str, refusal: object = None) -> ExecuteError:
        scope.response_receiver.close()
        scope.request_receiver.close()
        return ExecuteError(kind, refusal)

    data = await scope.response_receiver.recv()
    if data is None:
        raise fail("closed")
    try:
        envelope = server_frame.decode(data)
    except FrameError as cause:
        raise fail("frame") from cause
    if isinstance(envelope, server_frame.ResponseFinish):
        raise fail("unanswered")
    if not isinstance(envelope, server_frame.Response):
        raise fail("misrouted")
    try:
        answer = response.decode(envelope.payload)
    except Exception as cause:
        raise fail("response") from cause
    if answer == "unsupported":
        raise fail("unsupported")
    if isinstance(answer, response.ErrorVariant):
        raise fail("provider", answer.error)
    if answer != "connected":
        raise fail("misrouted")
    incoming: asyncio.Queue[bytes | None] = asyncio.Queue()
    outgoing: asyncio.Queue[bytes | None] = asyncio.Queue()
    _spawn(_inward(scope.response_receiver, incoming))
    _spawn(_outward(scope.request_receiver, outgoing, handle, scope.scope))
    connection = Connection.local(_drain(incoming), _Outgoing(outgoing, scope.response_receiver))
    try:
        handshook = await connect(connection, authenticator, IPv4Address("0.0.0.0"))
    except Exception as cause:
        connection.close()
        raise ExecuteError("handshake") from cause
    daemon, router = SocketHandle.open(handshook.connection, cancels)
    run = asyncio.get_running_loop().create_task(router.run())
    return Connected(daemon, handshook.peer, run)


async def _drain(queue: asyncio.Queue[bytes | None]) -> AsyncIterator[bytes]:
    """The acceptor's frames, in order, until the feed ends."""
    while True:
        item = await queue.get()
        if item is None:
            return
        yield item


async def _inward(responses: Receiver[bytes], incoming: asyncio.Queue[bytes | None]) -> None:
    """Every response after the first, the acceptor's server frames, fed
    to the router whole; the finish, or the connection going, ends the
    feed, which ends the router."""
    try:
        while True:
            data = await responses.recv()
            if data is None:
                return
            try:
                frame = server_frame.decode(data)
            except FrameError:
                return
            if not isinstance(frame, server_frame.Response):
                return
            try:
                answer = response.decode(frame.payload)
            except Exception:
                continue
            if isinstance(answer, response.FrameVariant):
                incoming.put_nowait(answer.frame)
    finally:
        incoming.put_nowait(None)


async def _outward(requests: Receiver[bytes], outgoing: asyncio.Queue[bytes | None], provider: Handle, scope: int) -> None:
    """The one channel the provider opens, waited for; then every client
    frame the handle writes, sent on it as a channel response, and the
    channel finished when the handle is gone."""
    channel: int | None = None
    while channel is None:
        data = await requests.recv()
        if data is None:
            return
        try:
            frame = server_frame.decode(data)
        except FrameError:
            continue
        if isinstance(frame, server_frame.ChannelRequest):
            channel = frame.channel
    while True:
        item = await outgoing.get()
        if item is None:
            break
        try:
            await provider.send_channel_response(scope, channel, item)
        except Exception:
            return
    try:
        await provider.send_channel_response_finish(scope, channel)
    except Exception:
        return
