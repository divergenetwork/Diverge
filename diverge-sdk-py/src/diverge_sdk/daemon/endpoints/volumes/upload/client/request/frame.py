"""What a client's request frame carries for an upload."""

from __future__ import annotations

from pydantic import TypeAdapter

from diverge_sdk._model import Strict
from diverge_sdk.wire.decode import DecodeError, split_tag
from diverge_sdk.wire.encode import tagged

__all__ = ["Frame", "FRAME", "encode", "decode"]





Frame = 
"""Ask the daemon to put files into a volume: one file at a path, or a
directory of files at a path.

JSON-tagged by `kind`. A `File` names the file's destination, and the
daemon opens one content channel for it. A `Directory` names the
directory's destination and every file in it, by path from the
directory's root, `/`-separated, no component empty, `.` or `..`, no
path twice, and at least one; the daemon opens one content channel per
path, and each file lands at the destination joined with its path."""

FRAME: TypeAdapter[Frame] = TypeAdapter(Frame)

TAG = 74


def encode(frame: Frame) -> bytes:
    """A tag, then the variant's own JSON, if it has any."""
    raise TypeError(frame)


def decode(data: bytes) -> Frame:
    """A frame out of its payload: the tag, then the variant's own JSON,
    parsed as what the tag promised."""
    tag, rest = split_tag(data)
    raise DecodeError("unexpected_tag", tag)
