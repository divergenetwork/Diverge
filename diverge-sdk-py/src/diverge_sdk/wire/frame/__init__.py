"""The wire frame.

Every message is one WebSocket BINARY frame:

    [type: u8][scope: u32 big-endian][channel: u32 big-endian][payload...]

`type` leads so a reader learns what a frame is before anything else.
No length prefix: WebSocket already delimits messages. Nine bytes,
always, fixed rather than varint-encoded, so the payload starts at a
constant offset.

A SCOPE is one client request and everything that follows from it: the
client chooses the number and every later frame in either direction
carries it. A CHANNEL is one exchange inside a scope; channel `0` is
the answer to the client's own request, and any other was opened by a
channel request, which BOTH sides send. The numbering is per sender: a
client's channel 5 and a server's channel 5 are different channels,
told apart by the direction a frame travelled. A channel carries
exactly one request, so a duplex exchange is TWO channels. A stream
ends at its finish frame and nowhere else: a quiet channel is a channel
still running.

Each end sends exactly one handshake (auth) frame first, see
`wire.handshake`; a token one end does not accept is followed by a
close and nothing else. Growth happens in payloads, never in the type
byte, so an unfamiliar type is malformed rather than tolerated.

What a client sends is `client`, what a server sends is `server`, and
the handshake's payloads are `auth`; the header, the type bytes and the
envelope's error are this module's.
"""

from typing import TYPE_CHECKING

from diverge_sdk._lazy import submodules

from .error import *  # noqa: F403
from .kind import *  # noqa: F403

if TYPE_CHECKING:
    from . import (
        auth as auth,
        client as client,
        server as server,
    )

if not TYPE_CHECKING:
    __getattr__, __dir__ = submodules(__name__, ("auth", "client", "server"))
