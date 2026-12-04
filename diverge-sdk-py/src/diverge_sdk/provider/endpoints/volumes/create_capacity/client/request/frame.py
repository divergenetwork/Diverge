"""What a client's request frame carries for a create capacity request."""

from __future__ import annotations

from typing import TypeAlias

from diverge_sdk.wire.decode import DecodeError, split_tag

__all__ = ["Frame", "TAG", "encode", "decode"]

Frame: TypeAlias = None
"""Ask how large a volume may be made, as of now. Carries
nothing: the tag is the whole request, and the caller is the
connection's identity. A unit struct: in its JSON form, `null`."""

TAG = 9
"""This frame's tag among the scope-opening requests; see the table in
`provider.endpoints`."""


def encode(frame: Frame = None) -> bytes:
    """One byte, and nothing to serialize."""
    del frame
    return bytes((TAG,))


def decode(data: bytes) -> Frame:
    """The request out of its payload: the tag, and anything after it
    ignored."""
    tag, _ = split_tag(data)
    if tag != TAG:
        raise DecodeError("unexpected_tag", tag)
    return None
