"""What a client's request frame carries for an expose url."""

from __future__ import annotations

from typing import TypeAlias

from diverge_sdk.wire.decode import DecodeError, split_tag

__all__ = ["Frame", "TAG", "encode", "decode"]

Frame: TypeAlias = None
"""Ask the provider for the base URL of the caller's identity.

Carries nothing. The identity is the connection's, which the provider
knows and the connector does not choose, so there is nothing to say
beyond the asking. A unit struct: in its JSON form, `null`."""

TAG = 30
"""This frame's tag among the scope-opening requests. See the table in
`provider.endpoints` for the whole allocation."""


def encode(frame: Frame = None) -> bytes:
    """One byte, and no serialization: there is nothing to serialize."""
    del frame
    return bytes((TAG,))


def decode(data: bytes) -> Frame:
    """The request out of its payload: no bytes is `empty`, another tag
    `unexpected_tag`; anything after the tag is ignored rather than
    refused."""
    tag, _ = split_tag(data)
    if tag != TAG:
        raise DecodeError("unexpected_tag", tag)
    return None
