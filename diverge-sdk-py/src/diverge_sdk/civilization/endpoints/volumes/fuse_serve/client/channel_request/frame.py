"""What a client's channel request frame carries on the civilization's FUSE
serve scope."""

from __future__ import annotations

from typing import TypeAlias

from diverge_sdk.provider.endpoints.volumes.fuse_serve.client import channel_request as provider
from diverge_sdk.wire.cancel import Cancels

__all__ = ["Frame", "CANCELS", "encode", "decode"]

Frame: TypeAlias = provider.Frame
"""The provider's FUSE serve channel requests, the same tags and the
same bodies: `0` to `8` the nine asks, `9` the cancel, `10` the file
tree. See `provider.endpoints.volumes.fuse_serve.client.channel_request.Frame`.

An alias rather than a re-export because this module is real: the path
says this scope's channel requests live here, and they do, rather than
naming somewhere else and hoping a reader follows."""

CANCELS: Cancels = provider.CANCELS
"""What the request says of cancels: the provider's, as the frame is."""


def encode(frame: Frame) -> bytes:
    """The provider's encoding, byte for byte."""
    return provider.encode(frame)


def decode(data: bytes) -> Frame:
    """The provider's decoding: a channel request that will not read is
    the provider scope's own `DecodeError`."""
    return provider.decode(data)
