"""What the client answers a content channel with."""

from __future__ import annotations

from typing import TypeAlias

from diverge_sdk.provider.endpoints.volumes.write.client import channel_response as write

__all__ = ["Frame", "encode", "decode"]

Frame: TypeAlias = write.Frame
"""The provider's volume write content frame, byte for byte: a body
piece, the bytes as they are, or an error that abandons the file. See
`provider.endpoints.volumes.write.client.channel_response.Frame`."""


def encode(frame: Frame) -> bytes:
    """The provider's encoding."""
    return write.encode(frame)


def decode(data: bytes) -> Frame:
    """The provider's decoding."""
    return write.decode(data)
