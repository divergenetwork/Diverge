"""What a server's response frame carries for a listen."""

from __future__ import annotations

from typing import Literal

from pydantic import TypeAdapter

from diverge_sdk._model import Strict
from diverge_sdk.provider.endpoints._postcard import PostcardError, Reader, Writer
from diverge_sdk.provider.endpoints.daemons._postcard import read_identity, write_identity
from diverge_sdk.shared.identity import Identity
from diverge_sdk.wire.decode import DecodeError, split_tag

from .message import Message

__all__ = ["Frame", "FRAME", "MessageVariant", "encode", "encode_message", "decode"]


class MessageVariant(Strict):
    """A message sent to the caller. Tag `0`, then the sender's identity
    as postcard, then the body's bytes as they are, to the end."""

    message: Message


Frame = MessageVariant | Literal["unsupported", "already_open"]
"""One frame of a listen: a message, in the order the provider queued
them, each taken from the queue as the caller's room allows (which is
the sender's receipt); or a refusal, sent first and alone, the finish
following it: `unsupported` (tag `1`), a provider that relays no
messages; `already_open` (tag `2`), a listen open already on this
connection, or under this identity on another. The finish follows the
caller's cancel or its connection ending, and nothing else."""

FRAME: TypeAdapter[Frame] = TypeAdapter(Frame)

MESSAGE = 0
UNSUPPORTED = 1
ALREADY_OPEN = 2


def encode_message(from_: Identity, body: bytes) -> bytes:
    """A message's frame, written from its parts: what a provider sends
    without building a `Message` first."""
    writer = Writer().u8(MESSAGE)
    write_identity(writer, from_)
    return writer.raw(body).finish()


def encode(frame: Frame) -> bytes:
    """The tag, then the message's identity and body, or nothing."""
    if frame == "unsupported":
        return bytes((UNSUPPORTED,))
    if frame == "already_open":
        return bytes((ALREADY_OPEN,))
    return encode_message(frame.message.from_, frame.message.body)


def decode(data: bytes) -> Frame:
    """A frame out of its payload: the tag, then the identity read off
    the front and the rest the body."""
    tag, rest = split_tag(data)
    if tag == MESSAGE:
        reader = Reader(rest)
        try:
            sender = read_identity(reader)
        except PostcardError as cause:
            raise DecodeError("body") from cause
        return MessageVariant(message=Message.model_validate({"from": sender, "body": reader.rest()}))
    if tag == UNSUPPORTED:
        return "unsupported"
    if tag == ALREADY_OPEN:
        return "already_open"
    raise DecodeError("unexpected_tag", tag)
