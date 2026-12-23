"""What the civilization asks on a connect, and the answers to it."""

from __future__ import annotations

import asyncio
from collections.abc import AsyncIterator
from dataclasses import dataclass
from typing import TypeAlias

from diverge_sdk.wire.client.handle import Handle
from diverge_sdk.wire.credit import Receiver
from diverge_sdk.wire.frame import server as server_frame
from diverge_sdk.wire.frame.error import FrameError

from ...server import channel_request
from .. import channel_response

__all__ = ["Ask", "AskMessage", "AskMessageCancel", "Asks", "Answers"]


@dataclass(frozen=True, slots=True)
class AskMessage:
    """The tool asks the agent the connect is held for something. The
    Rust's `Ask::Message`."""

    channel: int
    """The channel the answers go on."""
    message: channel_request.Message
    """What is asked."""


@dataclass(frozen=True, slots=True)
class AskMessageCancel:
    """The tool wants no more of a message's watch. The Rust's
    `Ask::MessageCancel`."""

    channel: int
    """The channel, to be finished and nothing else."""
    cancel: channel_request.MessageCancel
    """Which message."""


Ask: TypeAlias = AskMessage | AskMessageCancel
"""One thing the civilization asked on a connect, with the number of the
channel it opened to ask it: what an answer quotes."""


class Answers:
    """The answering half of a connect's asks: every answer names the
    channel its `Ask` came on. One serves every task that answers: it
    holds nothing but the handle and the scope's number."""

    __slots__ = ("_handle", "_scope")

    def __init__(self, handle: Handle, scope: int) -> None:
        self._handle = handle
        self._scope = scope

    async def send(self, channel: int, answer: channel_response.Frame) -> None:
        """One answer on a message's channel. The wire's `SendError`
        says no later answer will go out either: the connect is over. An
        answer that is not the frame raises its encoder's own error,
        before anything is sent: the Rust's type could not hold it."""
        await self._handle.send_channel_response(self._scope, channel, channel_response.encode(answer))

    async def finish(self, channel: int) -> None:
        """The channel's finish: the answer is whole. Sent for every ask,
        one answered with nothing among them."""
        try:
            await self._handle.send_channel_response_finish(self._scope, channel)
        except Exception:
            return

    async def over(self, channel: int) -> None:
        """Returns once the answer on `channel` is over before its own
        finish: the connect finished, or the connection ended. What an
        answer that follows a source of its own (a watch) waits on
        beside that source."""
        await self._handle.answer_over(self._scope, channel)


class Asks:
    """The channels the civilization opens on one connect, in the order it
    opened them: what `execute_attended` hands back beside the tool. The
    rules:

    1. **One at a time.** The civilization may have one ask on its way and no
       more: it sends the next only once this end has taken the last. So
       an ask is taken as soon as it is there, and answered on a task of
       the taker's own; an ask held untaken holds back every ask behind
       it, a cancel among them.
    2. **An ask that does not read** is one this end cannot serve: its
       channel is finished with nothing before it, here, and it is not
       handed on.
    3. **Ended with the scope.** `next` is `None` once the connect is
       over, however it ended.

    `close`, or leaving an `async for`, lets go of the asks: what the
    Rust's drop does. Nothing is sent, and what the civilization asks on the
    connect from then on goes unanswered until the scope ends."""

    __slots__ = ("_requests", "_answers")

    def __init__(self, requests: Receiver[bytes], handle: Handle, scope: int) -> None:
        self._requests: Receiver[bytes] | None = requests
        self._answers = Answers(handle, scope)

    async def next(self) -> Ask | None:
        """The next ask: rules 1 to 3."""
        while True:
            requests = self._requests
            if requests is None:
                return None
            data = await requests.recv()
            if data is None:
                self._requests = None
                return None
            try:
                frame = server_frame.decode(data)
            except FrameError:
                continue
            if not isinstance(frame, server_frame.ChannelRequest):
                continue
            try:
                asked = channel_request.decode(frame.payload)
            except Exception:
                # Rule 2.
                await self._answers.finish(frame.channel)
                continue
            if isinstance(asked, channel_request.MessageVariant):
                return AskMessage(frame.channel, asked.message)
            return AskMessageCancel(frame.channel, asked.message_cancel)

    def answers(self) -> Answers:
        """What answers the asks: one for every task that answers."""
        return self._answers

    def close(self) -> None:
        """Read nothing more: the scope's asks are let go of."""
        requests, self._requests = self._requests, None
        if requests is not None:
            requests.close()

    def __aiter__(self) -> AsyncIterator[Ask]:
        return self._iterate()

    async def _iterate(self) -> AsyncIterator[Ask]:
        """Reading to the end; leaving the loop early closes it."""
        try:
            while True:
                ask = await self.next()
                if ask is None:
                    return
                yield ask
        finally:
            self.close()


_answering: set[asyncio.Task[None]] = set()
"""The asks being answered, held so that none is collected while it
runs."""


async def refuse(asks: Asks) -> None:
    """Answer every ask on a connect whose caller serves no message: a message
    with `not_connected`, a cancel with nothing, each then finished. What
    `execute` runs for a connect made by hand, so that the civilization's asks
    are always taken and always answered. Each ask is answered on a task
    of its own, and this returns once the connect is over."""
    answers = asks.answers()
    loop = asyncio.get_running_loop()
    while True:
        ask = await asks.next()
        if ask is None:
            return
        task = loop.create_task(_refuse(answers, ask))
        _answering.add(task)
        task.add_done_callback(_answering.discard)


async def _refuse(answers: Answers, ask: Ask) -> None:
    """One ask refused. An answer the connection would not take is the
    connect over: the finish is tried all the same, and nobody is left
    to tell."""
    if isinstance(ask, AskMessage):
        try:
            await answers.send(ask.channel, "not_connected")
        except Exception:
            pass
    await answers.finish(ask.channel)
