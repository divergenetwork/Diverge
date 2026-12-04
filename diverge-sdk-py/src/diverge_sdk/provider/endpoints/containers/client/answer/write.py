"""The content of a write this end started, when the provider asks for
it."""

from __future__ import annotations

from collections.abc import AsyncGenerator

from diverge_sdk import CHUNK_SIZE
from diverge_sdk.wire.client.handle import Handle

from ..encoders import Encoders
from ..writes import Content, Writes
from .send import Stop, finish, respond

__all__ = ["write"]


async def _pieces(content: Content) -> AsyncGenerator[bytes, None]:
    """Content's pieces in order: the one piece of a whole content, or
    each piece as it comes."""
    if isinstance(content, bytes):
        yield content
        return
    async for piece in content:
        yield piece


async def write(handle: Handle, scope: int, channel: int, write_id: int, writes: Writes, encoders: Encoders) -> None:
    """The pending content under `write_id` as body frames of at most the
    chunk size, then the finish; an error frame, then the finish, for
    content that failed part-way (a piece that raised, with its words) or
    an id nothing was started under. A body that will not encode stops
    the answer, and the source is read no further."""
    content = writes.take(write_id)
    if content is None:
        data = encoders.write_error(f"no write {write_id} is pending")
        if data is not None:
            await respond(handle, scope, channel, data)
        return await finish(handle, scope, channel)
    pieces = _pieces(content)
    try:
        while True:
            try:
                piece = await anext(pieces)
            except StopAsyncIteration:
                break
            except Exception as error:
                data = encoders.write_error(str(error))
                if data is not None:
                    await respond(handle, scope, channel, data)
                break
            for at in range(0, len(piece), CHUNK_SIZE):
                body = encoders.write_body(piece[at : at + CHUNK_SIZE])
                if body is None:
                    raise Stop()
                await respond(handle, scope, channel, body)
    finally:
        # Read no further: the source is let go of.
        await pieces.aclose()
    await finish(handle, scope, channel)
