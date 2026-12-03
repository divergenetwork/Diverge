"""What a server's response frame carries for a listen."""

from __future__ import annotations

from typing import Literal

from pydantic import TypeAdapter

from diverge_sdk._model import Strict
from diverge_sdk.shared import error as shared_error
from diverge_sdk.wire.decode import DecodeError, parse, split_tag
from diverge_sdk.wire.encode import json, tagged

from .message import Message

__all__ = ["Frame", "FRAME", "MessageVariant", "ErrorVariant", "encode", "decode"]


class MessageVariant(Strict):
    """One message sent to the daemon (rule 1). Tag `0`."""

    message: Message


class ErrorVariant(Strict):
    """A failure. Tag `3`.

    See `shared.error.Error` for why it says so little."""

    error: shared_error.Error


Frame = MessageVariant | Literal["forbidden"] | ErrorVariant
"""A listen's answer: a message, the count of those missed, forbidden, or
a failure.

A listen is a stream kept open. Zero or more `Message`s and
`Skipped`s, for the scope's life; the finish follows the client's
cancel, the client's connection ending, or exactly one `Error`; or the
scope is exactly one `Forbidden`, then the finish. A payload leads
with one byte saying which — `0` for `Message`, `1` for `Skipped`, `2`
for `Forbidden`, `3` for `Error`. The rules:

1. **The message on the wire.** After the tag, a `u32`, big-endian,
   then that many bytes of JSON — an object with the members
   `provider` and `from`, each an identity — then the body, raw to the
   end of the payload, as a download's chunk lays out its path and its
   body.
2. **In the order taken.** Messages come in the order the daemon took
   them from its providers, whichever provider each came through.
3. **Skipped.** A listener that fell further behind than the daemon
   keeps is sent exactly one `Skipped`, carrying how many messages it
   missed, as JSON, and the messages after them follow.

# A finish with nothing is an answer

The client cancelled before anything was sent, or the request was not
served: a scope that finishes with no response before it is that, not
a failure. An `Error` is a failure: the daemon could not listen, for
whatever reason it knows.

# Forbidden

`Forbidden` is an answer every endpoint has: the account the request
is served for — the connection's — or the tool the request came from
holds no grant allowing what the request asks, and nothing changed. It
comes as an error does: exactly one, with nothing before it, then the
finish. See `grant`.

# As JSON

For a client that prints what the daemon answered: the variant, snake
case, over its payload — `{"message":…}`, `{"skipped":…}` — and a bare
variant the string alone — `"forbidden"`. The body is standard base64.
The wire is the tag byte and the payload, never this."""

FRAME: TypeAdapter[Frame] = TypeAdapter(Frame)

MESSAGE = 0
SKIPPED = 1
FORBIDDEN = 2
ERROR = 3


def encode(frame: Frame) -> bytes:
    """A tag, then the variant's own JSON, if it has any."""
    if isinstance(frame, MessageVariant):
        return tagged(MESSAGE, json(frame.message))
    if isinstance(frame, ErrorVariant):
        return tagged(ERROR, shared_error.encode(frame.error))
    return tagged(FORBIDDEN)


def decode(data: bytes) -> Frame:
    """A frame out of its payload: the tag, then the variant's own JSON,
    parsed as what the tag promised."""
    tag, rest = split_tag(data)
    if tag == MESSAGE:
        return MessageVariant(message=parse(Message, rest))
    if tag == FORBIDDEN:
        return "forbidden"
    if tag == ERROR:
        return ErrorVariant(error=shared_error.decode(rest))
    raise DecodeError("unexpected_tag", tag)
