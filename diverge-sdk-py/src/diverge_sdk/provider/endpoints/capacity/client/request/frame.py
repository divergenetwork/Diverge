"""What a client's request frame carries for an capacity request."""

from __future__ import annotations

from typing import TypeAlias

from diverge_sdk.wire.decode import DecodeError, split_tag

__all__ = ["Frame", "TAG", "encode", "decode"]

Frame: TypeAlias = None
"""Ask a provider how much the caller may still use.

Carries nothing: the tag is the whole request. There is nothing to ask
about beyond the asking, and a field that narrowed the question would
be a field a provider had to interpret before it could say the one
thing it knows. The byte is what every scope-opening request spends to
name itself, which is what makes an empty payload a REQUEST rather than
an empty payload. A unit struct: in its JSON form, `null`."""

TAG = 23
"""This frame's tag among the scope-opening requests: one byte at the
front of the payload, which is what tells a reader which request it
holds. See the table in `provider.endpoints` for the whole
allocation."""


def encode(frame: Frame = None) -> bytes:
    """One byte, and no serialization: there is nothing to serialize."""
    del frame
    return bytes((TAG,))


def decode(data: bytes) -> Frame:
    """The request out of its payload. No bytes at all is the `empty`
    error, a tag naming another request `unexpected_tag`; anything after
    the tag is ignored rather than refused, since nothing defined
    follows it and bytes that do mean a peer knows something this
    version does not."""
    tag, _ = split_tag(data)
    if tag != TAG:
        raise DecodeError("unexpected_tag", tag)
    return None
