"""What a server's response frame carries for an announce."""

from __future__ import annotations

from typing import Literal

from pydantic import TypeAdapter

from diverge_sdk.wire.decode import DecodeError, split_tag

__all__ = ["Frame", "FRAME", "encode", "decode"]

Frame = Literal["already_open", "unsupported"]
"""An announce's one refusal: nothing is answered while an announce
stands, so every response it has refuses, sent first and alone, and the
finish follows. `already_open` (tag `0`): an announce is open on this
connection already. `unsupported` (tag `1`): the provider lists no
identities (no `discovery` capability)."""

FRAME: TypeAdapter[Frame] = TypeAdapter(Frame)

ALREADY_OPEN = 0
UNSUPPORTED = 1


def encode(frame: Frame) -> bytes:
    """One byte."""
    return bytes((ALREADY_OPEN if frame == "already_open" else UNSUPPORTED,))


def decode(data: bytes) -> Frame:
    """A frame out of its payload: the tag, and anything after it
    ignored."""
    tag, _ = split_tag(data)
    if tag == ALREADY_OPEN:
        return "already_open"
    if tag == UNSUPPORTED:
        return "unsupported"
    raise DecodeError("unexpected_tag", tag)
