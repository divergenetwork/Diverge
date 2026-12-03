"""One connection, as the scopes a client opens on it."""

from __future__ import annotations

import asyncio
from collections.abc import AsyncIterator
from dataclasses import dataclass, field

from ..cancel import Cancels, CancelledChannel, Protocol
from ..connection import Connection
from ..credit import Cancel, Ended, Filer, Kind, Outbox, Overrun, Post, Receiver, Window, file, receiver
from ..frame import client as client_frame
from ..frame import server as server_frame
from ..frame.error import FrameError
from .notice import Minter
from .received import Auth, Received, Request
from .scope_handle import ScopeHandle

__all__ = ["Session"]


@dataclass(slots=True)
class _Entry:
    """One open scope."""

    requests: Filer
    """Where the channels the CLIENT opens go, whole and in arrival
    order: one queue for all of them, the number in each header the
    client's."""
    cancels: Cancels
    """Which of the scope's channel requests cancel, and what: its
    request's own word, taken when the scope opened."""
    channels: dict[int, Filer] = field(default_factory=lambda: {})
    """The channels THIS end opened, by number, and where the client's
    answers on each go."""
    minter: Minter = field(default_factory=Minter)
    """How a channel number gets given back when its answer finishes."""
    responses: Window = field(default_factory=Window)
    """This end's room for responses in the scope."""
    asked: Window = field(default_factory=Window)
    """This end's room for channel requests in the scope."""
    answers: dict[int, Window] = field(default_factory=lambda: {})
    """This end's room on each channel the client opened, by the
    client's number."""
    handed: dict[int, Window] = field(default_factory=lambda: {})
    """The handle's own map of those windows, which each is handed into."""


def _end(entry: _Entry, why: Ended) -> bool:
    """Rule 8 of `wire.credit`, for everything under the scope: `True` if
    this ended the scope's own responses, which no finish and no cancel
    had ended before."""
    first = entry.responses.end(why)
    entry.asked.end(why)
    for window in entry.answers.values():
        window.end(why)
    return first


def _drop(entry: _Entry) -> None:
    """The entry let go of: its inbox and every channel this end opened
    in it end, as the Rust's queues do when their senders drop."""
    entry.requests.end()
    for channel in entry.channels.values():
        channel.end()
    entry.channels.clear()


class _Notice:
    """One scope's notice to its session: see `notice.Notice`."""

    __slots__ = ("_session", "_scope", "_entry")

    def __init__(self, session: Session, scope: int, entry: _Entry) -> None:
        self._session = session
        self._scope = scope
        self._entry = entry

    def _held(self) -> bool:
        return self._session._scopes.get(self._scope) is self._entry  # pyright: ignore[reportPrivateUsage]

    def write(self, data: bytes) -> None:
        self._session._write(data)  # pyright: ignore[reportPrivateUsage]

    @property
    def outbox(self) -> Outbox:
        return self._session._outbox  # pyright: ignore[reportPrivateUsage]

    def register(self, channel: int, receiver: Receiver[bytes]) -> None:
        if self._held():
            self._entry.channels[channel] = receiver
        else:
            receiver.end()

    def closed(self) -> None:
        if self._held() and self._entry.requests.closed:
            del self._session._scopes[self._scope]  # pyright: ignore[reportPrivateUsage]
            _end(self._entry, "scope")
            _drop(self._entry)

    def answered(self, channel: int) -> None:
        if self._held():
            self._entry.answers.pop(channel, None)


class Session:
    """A connection's server side: what a client starts on it, yielded as
    `Received` (a token, or a request beside the `ScopeHandle` that
    answers it), read with `recv` or `async for`. That is the whole of a
    server's outer loop: take an item, judge or serve it, take the next.

    Why this is not a router: a client arranges where a scope's frames
    will go BEFORE opening it, so its half holds those arrangements.
    Nothing here can arrange a SCOPE, since a server is told about one,
    so what would have been a router is a loop that reads frames and
    hands out the ones that open something. A channel this end opens is
    this end's to number, and its answer has somewhere to land before it
    arrives.

    The loop runs from the moment the session is made, whether or not
    anyone reads what it yields: every frame on the connection comes
    through it, and none waits on a reader. Serve each scope in a task of
    its own; a handler awaited inside the loop that takes the next item
    stalls only the taking, never the connection.

    Every queue holds one frame ahead of its reader and the finish
    behind it, so filing a frame always fits: the client sends only into
    room this end's reader gave it. A frame that finds no room broke the
    rule and ends the connection.

    The session is built on a connection whose handshake is over, so it
    sends no token. One that arrives is yielded as `Auth`, for the holder
    to end the connection on.

    The rules of a cancel, here (see `wire.cancel`):

    1. Before room. A channel request is first asked whether it is one of
       its scope's cancels; a cancel is not filed in the scope's queue, so
       it spends no room and cannot overrun it.
    2. A scope's cancel ends every window under the scope and takes the
       scope out, which ends its inbox and every channel this end opened
       in it; the session sends the cancel's own finish and the scope's,
       in that order, and the scope's handle sends nothing after.
    3. A channel's cancel ends the window of the channel it names, if the
       client has one open under that number; the session sends that
       channel's finish and the cancel's own.
    4. A cancel for what is over (a scope taken out, a channel finished,
       a number never opened) is finished and is nothing.

    And a channel request in a scope whose handler takes no more of them
    is finished at once: no one will answer it."""

    def __init__(self, connection: Connection, protocol: Protocol) -> None:
        """Take a connection whose handshake is done, however it was made,
        and start reading it, inside the running event loop. `protocol`
        is the table of the requests this connection carries: what each
        says of cancels, by which the session acts on one where it
        arrives."""
        self._connection = connection
        self._protocol = protocol
        self._scopes: dict[int, _Entry] = {}
        self._received: Receiver[Received] = Receiver()
        self._run = asyncio.get_running_loop().create_task(self._loop())

    def _outbox(self, post: Post) -> None:
        """Where this end's readers post the credits they owe. A server's
        readers are armed with no cancel, so a cancel posted here is
        nothing."""
        if not isinstance(post, Cancel):
            self._write(server_frame.encode(server_frame.Credit(post.scope, post.channel, int(post.kind))))

    async def recv(self) -> Received | None:
        """The next token or request; `None` once the connection has ended
        and everything it yielded was taken."""
        return await self._received.recv()

    def __aiter__(self) -> AsyncIterator[Received]:
        return aiter(self._received)

    def close(self) -> None:
        """Close the connection: every scope on it is over."""
        self._connection.close()

    async def wait_closed(self) -> None:
        """Wait until the session's loop has ended with its connection."""
        await asyncio.shield(self._run)

    def _write(self, data: bytes) -> None:
        """One whole frame out; a write that fails is the connection gone,
        which every scope on it is about to learn, and is dropped."""
        try:
            self._connection.send(data)
        except Exception:
            return

    def _post(self, *frames: server_frame.ServerFrame) -> None:
        """Frames out, in the order given."""
        for frame in frames:
            self._write(server_frame.encode(frame))

    async def _loop(self) -> None:
        """Every frame read, routed, or yielded, until the connection ends
        or a frame overruns its queue."""
        try:
            while True:
                data = await self._connection.frames.recv()
                if data is None:
                    return
                try:
                    frame = client_frame.decode(data)
                except FrameError:
                    continue
                if isinstance(frame, client_frame.Auth):
                    self._received.push(Auth(frame.payload))
                elif isinstance(frame, client_frame.Request):
                    handle = self._open(frame.scope, frame.payload)
                    if handle is not None:
                        self._received.push(Request(frame.payload, handle))
                elif self._route(frame, data) is not None:
                    self._connection.close()
                    return
        finally:
            # Rule 8 of `wire.credit` for the whole connection.
            for entry in self._scopes.values():
                _end(entry, "connection")
                _drop(entry)
            self._scopes.clear()
            self._received.end()

    def _open(self, scope: int, payload: bytes) -> ScopeHandle | None:
        """Make a scope's inbox and windows, and hand them out: `None` for
        a scope that is already open. An entry whose inbox is closed is a
        scope whose handle is done with it, and it is overwritten rather
        than refused: a client may reuse a scope number once that scope
        has ended."""
        old = self._scopes.get(scope)
        if old is not None and not old.requests.closed:
            return None
        entry = _Entry(receiver(self._outbox, scope, 0, True), self._protocol(payload))
        if old is not None:
            _end(old, "scope")
            _drop(old)
        self._scopes[scope] = entry
        return ScopeHandle(
            scope, entry.requests, entry.responses, entry.asked, entry.handed, entry.minter, _Notice(self, scope, entry)
        )

    def _route(
        self,
        frame: client_frame.ChannelRequest
        | client_frame.ChannelResponse
        | client_frame.ChannelResponseFinish
        | client_frame.Credit,
        data: bytes,
    ) -> Overrun | None:
        """Route one frame that is not a request or a token: an `Overrun`
        if it broke rule 7 of `wire.credit`."""
        entry = self._scopes.get(frame.scope)
        match frame:
            case client_frame.ChannelRequest(scope=scope, channel=channel, payload=payload):
                if entry is None:
                    return None
                # The scope's handler takes no more channel requests: no one
                # will answer this one, so it is finished at once.
                if entry.requests.closed:
                    self._post(server_frame.ChannelResponseFinish(scope, channel))
                    return None
                cancelled = entry.cancels.recognize(payload)
                if cancelled == "scope":
                    # Rule 2. Whichever of this and the handler's own finish
                    # ends the scope's responses first sends the scope's
                    # finish.
                    del self._scopes[scope]
                    first = _end(entry, "cancelled")
                    _drop(entry)
                    if first:
                        self._post(server_frame.ChannelResponseFinish(scope, channel), server_frame.ResponseFinish(scope))
                    else:
                        self._post(server_frame.ChannelResponseFinish(scope, channel))
                    return None
                if isinstance(cancelled, CancelledChannel):
                    # Rule 3, and rule 4 for a channel not open.
                    window = entry.answers.pop(cancelled.channel, None)
                    if window is not None and window.end("cancelled"):
                        self._post(
                            server_frame.ChannelResponseFinish(scope, cancelled.channel),
                            server_frame.ChannelResponseFinish(scope, channel),
                        )
                    else:
                        self._post(server_frame.ChannelResponseFinish(scope, channel))
                    return None
                # Its window is made and handed to the handle before the
                # request is filed, so whoever answers finds it.
                window = Window()
                entry.answers[channel] = window
                entry.handed[channel] = window
                return file(entry.requests, data)
            case client_frame.ChannelResponse(channel=channel):
                return file(None if entry is None else entry.channels.get(channel), data)
            case client_frame.ChannelResponseFinish(channel=channel):
                # Filed first, because the finish is what says the answer
                # ended rather than the connection.
                filer = None if entry is None else entry.channels.get(channel)
                overrun = file(filer, data)
                if entry is not None and filer is not None:
                    del entry.channels[channel]
                    filer.end()
                    entry.minter.free(channel)
                return overrun
            case client_frame.Credit(channel=channel, kind=byte):
                # Room on a stream this end sends. An unknown stream or kind
                # is nothing.
                kind = Kind.of(byte)
                if kind is None or entry is None:
                    return None
                if kind is Kind.REQUESTS:
                    entry.asked.apply(kind)
                elif channel == 0:
                    entry.responses.apply(kind)
                else:
                    window = entry.answers.get(channel)
                    if window is not None:
                        window.apply(kind)
                return None
