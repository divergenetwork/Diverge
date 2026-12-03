"""Whether an answer was taken."""

from __future__ import annotations

from typing import Literal

from pydantic import TypeAdapter

from diverge_sdk._model import Strict
from diverge_sdk.wire.decode import DecodeError, split_tag
from diverge_sdk.wire.encode import tagged

__all__ = ["Frame", "FRAME", "encode", "decode"]





Frame = Literal["delivered"] | Literal["not_delivered"]
"""Whether the daemon took a listener's answer as the request's: exactly
one of these on the answer's channel, then the finish. One byte, `0`
or `1`. As JSON, for a client that prints it, the variant's name in
snake case."""

FRAME: TypeAdapter[Frame] = TypeAdapter(Frame)

DELIVERED = 0
NOT_DELIVERED = 1


def encode(frame: Frame) -> bytes:
    """A tag, then the variant's own JSON, if it has any."""
    if frame == "delivered":
        return tagged(DELIVERED)
    return tagged(NOT_DELIVERED)


def decode(data: bytes) -> Frame:
    """A frame out of its payload: the tag, then the variant's own JSON,
    parsed as what the tag promised."""
    tag, rest = split_tag(data)
    if tag == DELIVERED:
        return "delivered"
    if tag == NOT_DELIVERED:
        return "not_delivered"
    raise DecodeError("unexpected_tag", tag)
