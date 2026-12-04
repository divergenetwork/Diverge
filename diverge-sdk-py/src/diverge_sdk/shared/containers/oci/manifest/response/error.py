"""Why a manifest frame could not be written."""

from __future__ import annotations

from typing import Literal

__all__ = ["EncodeError"]


class EncodeError(ValueError):
    """A manifest frame that could not be written: a media type of more
    bytes than a two-byte length can say, carrying how many there were.
    Carried rather than truncated, because a length that lies is a frame
    that reads somebody else's bytes as its own. A frame that could not
    be read is the shared `DecodeError`."""

    kind: Literal["media_type_length"]
    """Which: the one way."""
    length: int
    """How many bytes the media type was."""

    def __init__(self, length: int) -> None:
        super().__init__(f"manifest media type is {length} bytes, more than 65535")
        self.kind = "media_type_length"
        self.length = length
