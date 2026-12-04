"""What a client's request frame carries for a listen."""

from __future__ import annotations

from typing import TypeAlias

from diverge_sdk.wire.decode import DecodeError, split_tag

__all__ = ["Frame", "TAG", "encode", "decode"]

Frame: TypeAlias = None
"""Listen for the messages sent to the caller, and keep listening.

Carries nothing: the tag is the whole request, and the caller is the
connection's identity. A unit struct: in its JSON form, `null`."""

TAG = 27
"""This frame's tag among the scope-opening requests. See the table in
`provider.endpoints` for the whole allocation."""


def encode(frame: Frame = None) -> bytes:
    """One byte, and no serialization: there is nothing to serialize."""
    del frame
    return bytes((TAG,))


def decode(data: bytes) -> Frame:
    """The request out of its payload: the tag checked, and anything
    after it ignored rather than refused."""
    tag, _ = split_tag(data)
    if tag != TAG:
        raise DecodeError("unexpected_tag", tag)
    return None
