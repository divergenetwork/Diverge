"""What a server's response frame carries for an image stat."""

from __future__ import annotations

from typing import Literal

from pydantic import TypeAdapter

from diverge_sdk._model import Strict
from diverge_sdk.shared import error as shared_error
from diverge_sdk.wire.decode import DecodeError, split_tag
from diverge_sdk.wire.encode import tagged

from .... import _codec
from .stat import Stat, read_stat, write_stat

__all__ = ["Frame", "FRAME", "StatVariant", "ErrorVariant", "encode", "decode"]


class StatVariant(Strict):
    """The image examined. Tag `0`."""

    stat: Stat


class ErrorVariant(Strict):
    """A failure: a digest the caller owns no image by is one, and so is
    a provider that could not look. Tag `2`."""

    error: shared_error.Error


Frame = StatVariant | Literal["unsupported"] | ErrorVariant
"""The image examined, or the news that it could not be. One of these on
channel `0`, then the scope finishes. A payload leads with one byte
saying which (`0` `stat`, `1` `unsupported`, `2` `error`) and the rest is
the stat's postcard, nothing, or the error's JSON."""

FRAME: TypeAdapter[Frame] = TypeAdapter(Frame)

STAT = 0
UNSUPPORTED = 1
ERROR = 2


def encode(frame: Frame) -> bytes:
    """The tag, then the stat's postcard, nothing, or the error's JSON."""
    if isinstance(frame, StatVariant):
        return _codec.payload(STAT, frame.stat, write_stat)
    if isinstance(frame, ErrorVariant):
        return _codec.error_payload(ERROR, frame.error)
    return tagged(UNSUPPORTED)


def decode(data: bytes) -> Frame:
    """A frame out of its payload; a tag that names no variant is
    `unexpected_tag`."""
    tag, rest = split_tag(data)
    if tag == STAT:
        return StatVariant(stat=_codec.body(rest, read_stat))
    if tag == UNSUPPORTED:
        return "unsupported"
    if tag == ERROR:
        return ErrorVariant(error=shared_error.decode(rest))
    raise DecodeError("unexpected_tag", tag)
