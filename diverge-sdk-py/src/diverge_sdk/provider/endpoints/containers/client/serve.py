"""The loop that reads a run scope's server-opened channels and answers
each. Not part of the package's surface."""

from __future__ import annotations

import asyncio
from collections.abc import Callable

from diverge_sdk.provider.client.answerers import Answerers
from diverge_sdk.shared.containers.request.image import Image
from diverge_sdk.wire.client.handle import Handle
from diverge_sdk.wire.credit import Receiver
from diverge_sdk.wire.frame import server as server_frame

from .answer import answer
from .ask import Ask
from .encoders import Encoders
from .writes import Writes

__all__ = ["serve"]

_answering: set[asyncio.Task[None]] = set()
"""The answers in flight, held so that none is collected while it
runs."""


async def serve(
    requests: Receiver[bytes],
    handle: Handle,
    scope: int,
    image: Image,
    writes: Writes,
    answerers: Answerers,
    decode: Callable[[bytes], Ask | None],
    encoders: Encoders,
) -> None:
    """Read every channel request the provider opens on `scope` and answer
    it on a task of its own, until the scope's request stream ends.

    `decode` is the family's: its `server.channel_request.Frame` read into
    the one owned `Ask`, or `None` for one that will not read. `image` is
    the run's own, which a manifest or a blob, asked by digest alone,
    belongs to. A frame that is not a channel request is dropped. An ask
    that will not decode is a channel this end cannot serve, and is
    answered as such: the finish with nothing before it, the wire's
    could-not-serve, so the provider is never left waiting. Each answer
    runs on its own so several can be in flight at once: answers may be
    given in any order. The task running this cancelled stops reading,
    and lets go of the requests; answers in flight go on to their end."""
    loop = asyncio.get_running_loop()
    try:
        while True:
            data = await requests.recv()
            if data is None:
                return
            try:
                frame = server_frame.decode(data)
            except Exception:
                continue
            if not isinstance(frame, server_frame.ChannelRequest):
                continue
            channel = frame.channel
            try:
                ask = decode(frame.payload)
            except Exception:
                ask = None
            if ask is None:
                task = loop.create_task(_unserved(handle, scope, channel))
            else:
                task = loop.create_task(answer(handle, scope, channel, ask, image, writes, answerers, encoders))
            _answering.add(task)
            task.add_done_callback(_answering.discard)
    finally:
        requests.close()


async def _unserved(handle: Handle, scope: int, channel: int) -> None:
    """The empty finish of an ask this end cannot serve."""
    try:
        await handle.send_channel_response_finish(scope, channel)
    except Exception:
        pass
