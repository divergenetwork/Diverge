"""What a server's response frame carries for a message."""

from __future__ import annotations

from typing import Literal

from pydantic import Field, TypeAdapter

from diverge_sdk._model import Strict
from diverge_sdk.provider.endpoints._postcard import PostcardError, Reader, Writer
from diverge_sdk.wire.decode import DecodeError, split_tag

__all__ = ["Frame", "FRAME", "RateLimited", "RateLimitedFields", "encode", "decode"]


class RateLimitedFields(Strict):
    """What `rate_limited` carries."""

    retry_after: int = Field(ge=0, le=0xFFFF_FFFF)
    """The seconds until the window ends, rounded up: a `u32`, a postcard
    varint on the wire."""


class RateLimited(Strict):
    """The sender is over its window, and nothing was queued (rule 4).
    Tag `2`, then `retry_after` as a varint."""

    rate_limited: RateLimitedFields


Frame = Literal["delivered", "not_listening"] | RateLimited | Literal["unsupported", "already_open"]
"""A message's one answer. There is exactly one per scope, before the
finish, or none at all; it comes when the fate is known, which may be
long after the ask, and nothing times it out. A payload leads with one
byte saying which (`0` delivered, `1` not listening, `2` rate limited,
`3` unsupported, `4` already open) and only `rate_limited` carries
anything after it. The rules:

1. **Received is taken.** `delivered` is sent once the receiver's reader
   has taken the message off its queue.
2. **Nothing kept.** A receiver with no listen scope open is
   `not_listening` at once, and so is one whose listen scope ends before
   it took the message.
3. **The cancel.** The caller's cancel ends the scope where it arrives;
   nothing more is sent but the finishes, and nothing says whether the
   receiver had the message.
4. **The rate.** A send over its identity's window is `rate_limited`,
   and nothing is queued. Every send answered `delivered` or
   `not_listening`, and every send cancelled, counts toward the window.
5. **The refusals.** `not_listening`, `rate_limited`, `unsupported` (a
   provider that relays no messages) and `already_open` (a message open
   already on this connection) are each sent before anything is queued.
6. **No error.** A provider always knows who is listening, so no
   response fails.
7. **Any connected identity.** Sending requires neither being listed nor
   listening; the receiver need only be listening.

A scope that finishes with no response before it was cancelled, or not
served, and says nothing of whether the receiver took the message."""

FRAME: TypeAdapter[Frame] = TypeAdapter(Frame)

DELIVERED = 0
NOT_LISTENING = 1
RATE_LIMITED = 2
UNSUPPORTED = 3
ALREADY_OPEN = 4

_BARE: dict[str, int] = {
    "delivered": DELIVERED,
    "not_listening": NOT_LISTENING,
    "unsupported": UNSUPPORTED,
    "already_open": ALREADY_OPEN,
}


def encode(frame: Frame) -> bytes:
    """The tag, and `retry_after` as a varint for `rate_limited`."""
    if isinstance(frame, RateLimited):
        return Writer().u8(RATE_LIMITED).varint(frame.rate_limited.retry_after).finish()
    return bytes((_BARE[frame],))


def decode(data: bytes) -> Frame:
    """A frame out of its payload: the tag, then for `rate_limited` a
    `u32` varint, read off the front."""
    tag, rest = split_tag(data)
    if tag == DELIVERED:
        return "delivered"
    if tag == NOT_LISTENING:
        return "not_listening"
    if tag == RATE_LIMITED:
        try:
            retry_after = Reader(rest).varint()
        except PostcardError as cause:
            raise DecodeError("body") from cause
        if retry_after > 0xFFFF_FFFF:
            raise DecodeError("body")
        return RateLimited(rate_limited=RateLimitedFields(retry_after=retry_after))
    if tag == UNSUPPORTED:
        return "unsupported"
    if tag == ALREADY_OPEN:
        return "already_open"
    raise DecodeError("unexpected_tag", tag)
