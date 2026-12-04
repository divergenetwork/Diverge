"""A daemon connection the container's program opened, carried to the
caller's daemon."""

from __future__ import annotations

from diverge_sdk.provider.client.daemon import Daemon
from diverge_sdk.shared.containers.daemon.client import frame as client
from diverge_sdk.shared.containers.daemon.server import frame as server
from diverge_sdk.wire.client.handle import Handle

from ..encoders import Encoders, encoded
from .conduit import Half, carry
from .send import Stop, finish, respond

__all__ = ["daemon"]


async def daemon(
    handle: Handle, scope: int, channel: int, connection_id: int, session: Daemon, encoders: Encoders
) -> None:
    """The pair: the half this end opens is built first (a family that
    cannot open one, a connector, whose container's asks go to its runner,
    refuses the connection without a session having been made for it).
    The session is offered the connection; declined, the provider's
    channel is finished with nothing. Taken, this end opens its half,
    whose frames (the program's) the session reads, while every server
    frame the daemon sends goes out on the provider's channel until the
    session's stream ends; then the finish. A frame that will not encode
    ends the stream there."""
    payload = encoders.daemon_half(connection_id)
    if payload is None:
        return await finish(handle, scope, channel)
    half = Half(client.decode)
    from_daemon = await session.connect(connection_id, half.heard())
    if from_daemon is None:
        half.open(None)
        return await finish(handle, scope, channel)

    async def say(frame: server.Frame) -> None:
        data = encoded(server.encode, frame)
        if data is None:
            raise _Unencodable()
        await respond(handle, scope, channel, data)

    try:
        await carry(handle, scope, channel, half, payload, from_daemon, say)
    except _Unencodable:
        await finish(handle, scope, channel)


class _Unencodable(Stop):
    """A server frame that would not encode: the stream ends there, and
    the finish follows, as the Rust's `break` does."""
