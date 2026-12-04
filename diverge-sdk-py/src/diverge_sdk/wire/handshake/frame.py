"""The handshake's frames, written and read."""

from __future__ import annotations

from ..connection import Connection
from ..frame import client
from ..frame.error import FrameError
from .error import Error

__all__ = ["send", "receive"]


def send(connection: Connection, payload: bytes) -> None:
    """Send `payload` as a type `0` frame. The frame's layout is the same
    in both directions, so the client half's encoding serves either end.
    A connection already over is the `send` error."""
    try:
        connection.send(client.encode(client.Auth(payload)))
    except Exception as cause:
        raise Error("send", str(cause)) from cause


async def receive(connection: Connection) -> bytes:
    """The other end's next frame, which must be a type `0` frame: its
    payload, for the caller to read as the one the handshake expects
    there. The connection ending first is `ended`; any other frame is
    `not_auth`."""
    data = await connection.frames.recv()
    if data is None:
        raise Error("ended")
    try:
        frame = client.decode(data)
    except FrameError as cause:
        raise Error("not_auth") from cause
    if not isinstance(frame, client.Auth):
        raise Error("not_auth")
    return frame.payload
