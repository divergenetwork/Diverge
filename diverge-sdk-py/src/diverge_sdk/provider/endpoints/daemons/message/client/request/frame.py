"""What a client's request frame carries for a message."""

from __future__ import annotations

from diverge_sdk._model import Model
from diverge_sdk.provider.endpoints._postcard import PostcardError, Reader, Writer
from diverge_sdk.provider.endpoints.daemons._postcard import read_identity, write_identity
from diverge_sdk.shared.identity import Identity
from diverge_sdk.wire.decode import DecodeError, split_tag

__all__ = ["Frame", "TAG", "encode", "decode"]


class Frame(Model):
    """Send one message to one identity. On the wire the tag, then `to`
    as postcard (its two strings), then the body's bytes as they are, to
    the end of the payload: the body needs no length, since nothing
    follows it, and the provider relays it unread."""

    to: Identity
    """The receiver, by its identity: the one identity whose listen
    scope on this provider the message reaches."""
    body: bytes
    """The message, as the receiver's listen will hand it over."""


TAG = 28
"""This frame's tag among the scope-opening requests. See the table in
`provider.endpoints` for the whole allocation."""


def encode(frame: Frame) -> bytes:
    """The tag, the receiver as postcard, then the body."""
    writer = Writer().u8(TAG)
    write_identity(writer, frame.to)
    return writer.raw(frame.body).finish()


def decode(data: bytes) -> Frame:
    """The frame out of its payload: the tag checked, the receiver read
    off the front, and the rest the body."""
    tag, rest = split_tag(data)
    if tag != TAG:
        raise DecodeError("unexpected_tag", tag)
    reader = Reader(rest)
    try:
        to = read_identity(reader)
    except PostcardError as cause:
        raise DecodeError("body") from cause
    return Frame(to=to, body=reader.rest())
