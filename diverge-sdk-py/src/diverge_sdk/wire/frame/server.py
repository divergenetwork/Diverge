"""Frames a server sends.

A server answers the client's request, answers the channels a client
opens, opens channels of its own to ask for things along the way, gives
room on the streams it reads, and authenticates in the handshake. All of
it happens inside the scope the client's request opened; a server never
initiates one.

A channel is unique to the side that OPENED it: `ChannelRequest` mints
numbers in the server's space, and the channel-level replies quote
numbers from the CLIENT's. The gap at `1` is the client's scope-opening
request, which a server never sends.
"""

from __future__ import annotations

from dataclasses import dataclass

from .error import FrameError, join_header, split_header
from .kind import (
    AUTH,
    CHANNEL_REQUEST,
    CHANNEL_RESPONSE,
    CHANNEL_RESPONSE_FINISH,
    CREDIT,
    RESPONSE,
    RESPONSE_FINISH,
)

__all__ = [
    "ServerFrame",
    "Auth",
    "Response",
    "ResponseFinish",
    "ChannelRequest",
    "ChannelResponse",
    "ChannelResponseFinish",
    "Credit",
    "encode",
    "decode",
]


@dataclass(frozen=True, slots=True)
class Auth:
    """Type `0`. An end's handshake frame: see `wire.handshake`."""

    payload: bytes
    """The payload: see `frame.auth`."""


@dataclass(frozen=True, slots=True)
class Response:
    """Type `2` on channel `0`. One piece of the answer to the client's
    request."""

    scope: int
    """The scope."""
    payload: bytes
    """The response bytes."""


@dataclass(frozen=True, slots=True)
class ResponseFinish:
    """Type `3` on channel `0`. The scope is over. Nothing bearing it
    follows, on any channel."""

    scope: int
    """The scope."""


@dataclass(frozen=True, slots=True)
class ChannelRequest:
    """Type `4`. A request to the client, opening a channel in the
    SERVER's numbering. One request per channel, as for the client's."""

    scope: int
    """The scope this happens inside."""
    channel: int
    """A channel unique within the scope, minted by the server."""
    payload: bytes
    """The request bytes, tag included."""


@dataclass(frozen=True, slots=True)
class ChannelResponse:
    """Type `5`. One piece of the answer on a channel the CLIENT opened."""

    scope: int
    """The scope."""
    channel: int
    """The channel being answered, in the CLIENT's numbering."""
    payload: bytes
    """The response bytes."""


@dataclass(frozen=True, slots=True)
class ChannelResponseFinish:
    """Type `6`. The answer is complete and the channel is closed."""

    scope: int
    """The scope."""
    channel: int
    """The channel being answered, in the CLIENT's numbering."""


@dataclass(frozen=True, slots=True)
class Credit:
    """Type `7`. The reader of a stream gives its sender room for one
    more frame: see `wire.credit`. The payload is one byte, its kind."""

    scope: int
    """The scope."""
    channel: int
    """The channel whose stream it is, in the numbering of the end
    SENDING that stream; `0` for the scope's own."""
    kind: int
    """What it says, as its byte."""


ServerFrame = Auth | Response | ResponseFinish | ChannelRequest | ChannelResponse | ChannelResponseFinish | Credit
"""A frame sent by a server. `Response` and `ResponseFinish` answer the
client's own request, always channel `0`, so they name none; the
channel-level three each name one exchange out of many."""


def encode(frame: ServerFrame) -> bytes:
    """The nine bytes of header, then the payload's own. A scope-level
    frame names channel `0`."""
    match frame:
        case Auth(payload=payload):
            return join_header(AUTH, 0, 0, payload)
        case Response(scope=scope, payload=payload):
            return join_header(RESPONSE, scope, 0, payload)
        case ResponseFinish(scope=scope):
            return join_header(RESPONSE_FINISH, scope, 0)
        case ChannelRequest(scope=scope, channel=channel, payload=payload):
            return join_header(CHANNEL_REQUEST, scope, channel, payload)
        case ChannelResponse(scope=scope, channel=channel, payload=payload):
            return join_header(CHANNEL_RESPONSE, scope, channel, payload)
        case ChannelResponseFinish(scope=scope, channel=channel):
            return join_header(CHANNEL_RESPONSE_FINISH, scope, channel)
        case Credit(scope=scope, channel=channel, kind=kind):
            return join_header(CREDIT, scope, channel, bytes((kind,)))


def decode(data: bytes) -> ServerFrame:
    """One frame out of a whole message, as a client reads it. On a
    scope-level reply the channel is meaningless, so a non-zero one is
    ignored rather than rejected. A `request` from a server, or a type
    nobody defines, is `unknown_type`; a credit with no byte of payload
    is `truncated`."""
    header = split_header(data)
    scope, channel, payload = header.scope, header.channel, header.payload
    match header.type:
        case 0:
            return Auth(payload)
        case 2:
            return Response(scope, payload)
        case 3:
            return ResponseFinish(scope)
        case 4:
            return ChannelRequest(scope, channel, payload)
        case 5:
            return ChannelResponse(scope, channel, payload)
        case 6:
            return ChannelResponseFinish(scope, channel)
        case 7:
            if not payload:
                raise FrameError("truncated")
            return Credit(scope, channel, payload[0])
        case other:
            raise FrameError("unknown_type", other)
