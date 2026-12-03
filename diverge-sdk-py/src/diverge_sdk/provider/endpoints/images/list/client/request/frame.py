"""What a client's request frame carries for an image listing."""

from __future__ import annotations

from typing import TypeAlias

from diverge_sdk.wire.decode import DecodeError, split_tag

__all__ = ["Frame", "TAG", "encode", "decode"]

Frame: TypeAlias = None
"""Ask a provider which images the caller owns in its Store there.

A unit struct, because the question has no parameters: the answer is
every image the caller built, pushed or merged and has not deleted. It
still goes on the wire, since the payload's leading byte is what says
which request it is: exactly one byte, the tag. Its JSON form is
serde's for a unit struct, `null`."""

TAG = 14
"""This frame's tag among the scope-opening requests. See the table in
`provider.endpoints`."""


def encode(frame: Frame = None) -> bytes:
    """The tag, and nothing after it."""
    del frame
    return bytes((TAG,))


def decode(data: bytes) -> Frame:
    """Only the tag is read: nothing is `empty`, another tag
    `unexpected_tag`, and what follows it is ignored."""
    tag, _ = split_tag(data)
    if tag != TAG:
        raise DecodeError("unexpected_tag", tag)
    return None
