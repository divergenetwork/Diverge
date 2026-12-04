"""What a client's request frame carries for an announce."""

from __future__ import annotations

from diverge_sdk._model import Model
from diverge_sdk.shared import description
from diverge_sdk.shared.description import Description
from diverge_sdk.wire.decode import DecodeError, split_tag, text
from diverge_sdk.wire.encode import tagged, utf8

__all__ = ["Frame", "TAG", "encode", "decode"]


class Frame(Model):
    """Announce the caller to the provider's daemons list, and keep it
    there while the scope is open. On the wire the tag, then the
    announcement's text as its own UTF-8, to the end of the payload: no
    length, no JSON, and no bytes at all for none."""

    announcement: Description | None
    """The line the caller is listed with: one line of text, a
    `Description`; or none, listed with no text."""


TAG = 29
"""This frame's tag among the scope-opening requests. See the table in
`provider.endpoints` for the whole allocation."""


def encode(frame: Frame) -> bytes:
    """The tag, then the announcement's bytes, if any."""
    return tagged(TAG, None if frame.announcement is None else utf8(frame.announcement))


def decode(data: bytes) -> Frame:
    """The frame out of its payload: the tag checked; nothing after it is
    no announcement; anything else is UTF-8 that must be a
    `Description`, the `body` error otherwise."""
    tag, rest = split_tag(data)
    if tag != TAG:
        raise DecodeError("unexpected_tag", tag)
    if not rest:
        return Frame(announcement=None)
    announcement = text(rest)
    try:
        return Frame(announcement=description.new(announcement))
    except ValueError as cause:
        raise DecodeError("body") from cause
