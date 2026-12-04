"""Frames a client sends.

A client opens a scope, answers the requests a server makes inside one,
opens channels of its own, gives room on the streams it reads, and
authenticates in the handshake.

Nothing here is parsed: every payload is bytes. This layer splits a
header and names a frame kind; what a payload MEANS belongs to the
protocol carrying it, discriminated by a tag inside the payload.

`2` and `3` are the scope-level replies, and a client sends neither:
leaving the numbers unused rather than closing up keeps one number
meaning one thing in both directions.
"""

from __future__ import annotations

from dataclasses import dataclass

from .error import FrameError, join_header, split_header
from .kind import AUTH, CHANNEL_REQUEST, CHANNEL_RESPONSE, CHANNEL_RESPONSE_FINISH, CREDIT, REQUEST

__all__ = [
    "ClientFrame",
    "Auth",
    "Request",
    "ChannelRequest",
    "ChannelResponse",
    "ChannelResponseFinish",
    "Credit",
    "encode",
    "decode",
]


@dataclass(frozen=True, slots=True)
class Auth:
    """Type `0`. An end's handshake frame: see `wire.handshake`. No
    scope and no channel: nothing has been established yet, and this is
    what establishes it."""

    payload: bytes
    """The payload: see `frame.auth`."""


@dataclass(frozen=True, slots=True)
class Request:
    """Type `1`. A request that opens a scope. The scope is in the
    header and the CLIENT chose it: unique among the scopes it has
    open, free for reuse after the finish."""

    scope: int
    """The scope this opens."""
    payload: bytes
    """The request bytes, tag included."""


@dataclass(frozen=True, slots=True)
class ChannelRequest:
    """Type `4`. A request to the server, opening a channel in the
    CLIENT's numbering. One request per channel, and never a second; the
    number is not used again until the server's answer on it finished."""

    scope: int
    """The scope this happens inside."""
    channel: int
    """A channel unique within the scope, minted by the client."""
    payload: bytes
    """The request bytes, tag included."""


@dataclass(frozen=True, slots=True)
class ChannelResponse:
    """Type `5`. One piece of the answer on a channel the SERVER opened.
    Any number, including none."""

    scope: int
    """The scope."""
    channel: int
    """The channel being answered, in the SERVER's numbering."""
    payload: bytes
    """The response bytes."""


@dataclass(frozen=True, slots=True)
class ChannelResponseFinish:
    """Type `6`. The answer is complete and the channel is closed."""

    scope: int
    """The scope."""
    channel: int
    """The channel being answered, in the SERVER's numbering."""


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


ClientFrame = Auth | Request | ChannelRequest | ChannelResponse | ChannelResponseFinish | Credit
"""A frame sent by a client. The variants carry only what they can
have: a reply carries a scope and the channel it answers on, a
scope-opening request the scope it opens and no channel, and auth
comes before there is anything to carry."""


def encode(frame: ClientFrame) -> bytes:
    """The nine bytes of header, then the payload's own."""
    match frame:
        case Auth(payload=payload):
            return join_header(AUTH, 0, 0, payload)
        case Request(scope=scope, payload=payload):
            return join_header(REQUEST, scope, 0, payload)
        case ChannelRequest(scope=scope, channel=channel, payload=payload):
            return join_header(CHANNEL_REQUEST, scope, channel, payload)
        case ChannelResponse(scope=scope, channel=channel, payload=payload):
            return join_header(CHANNEL_RESPONSE, scope, channel, payload)
        case ChannelResponseFinish(scope=scope, channel=channel):
            return join_header(CHANNEL_RESPONSE_FINISH, scope, channel)
        case Credit(scope=scope, channel=channel, kind=kind):
            return join_header(CREDIT, scope, channel, bytes((kind,)))


def decode(data: bytes) -> ClientFrame:
    """One frame out of a whole message, as a server reads it. A type
    only a server sends, or none at all, is `unknown_type`; a credit
    with no byte of payload is `truncated`."""
    header = split_header(data)
    scope, channel, payload = header.scope, header.channel, header.payload
    match header.type:
        case 0:
            return Auth(payload)
        case 1:
            return Request(scope, payload)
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
