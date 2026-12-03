"""Sending an answer's frames, and its finish."""

from __future__ import annotations

import asyncio
from collections.abc import Awaitable, Callable
from typing import cast

from diverge_sdk import CHUNK_SIZE
from diverge_sdk.wire.client.handle import Handle

__all__ = ["Stop", "respond", "respond_pieces", "finish", "answer_over"]


class Stop(Exception):
    """An answer that ended before its finish: the frame would not
    encode, or the write failed. Nothing to report (the provider reads
    the channel's end) so nothing is carried."""

    def __init__(self) -> None:
        super().__init__("the answer stopped before its finish")


async def respond(handle: Handle, scope: int, channel: int, data: bytes | None) -> None:
    """One channel response, already encoded; `None` is a frame that
    would not encode, which stops the answer."""
    if data is None:
        raise Stop()
    try:
        await handle.send_channel_response(scope, channel, data)
    except Exception as cause:
        raise Stop() from cause


async def respond_pieces(
    handle: Handle, scope: int, channel: int, content: bytes, frame: Callable[[bytes], bytes | None]
) -> None:
    """Content as adjacent frames of at most `CHUNK_SIZE` each, `frame`
    encoding every piece. An empty content sends nothing: the frames are
    the bytes, and no bytes is no frame."""
    for at in range(0, len(content), CHUNK_SIZE):
        await respond(handle, scope, channel, frame(content[at : at + CHUNK_SIZE]))


async def finish(handle: Handle, scope: int, channel: int) -> None:
    """The finish: the answer complete."""
    try:
        await handle.send_channel_response_finish(scope, channel)
    except Exception as cause:
        raise Stop() from cause


async def answer_over(handle: Handle, scope: int, channel: int) -> None:
    """Returns once this end's answer on the server's channel is over
    before its own finish: the scope finished, or the connection ended.
    The Rust's `Handle::answer_over`, asked of a handle that has it; one
    that has not never returns, and its answer ends with its first send
    that fails."""
    over = cast("Callable[[int, int], Awaitable[None]] | None", getattr(handle, "answer_over", None))
    if over is not None:
        await over(scope, channel)
        return
    await asyncio.Event().wait()
