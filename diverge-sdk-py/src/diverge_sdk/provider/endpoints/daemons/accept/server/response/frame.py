"""What a server's response frame carries for an accept."""

from __future__ import annotations

from typing import Literal

from pydantic import TypeAdapter

from diverge_sdk._model import Strict
from diverge_sdk.shared import error as shared_error
from diverge_sdk.wire.decode import DecodeError, parse, split_tag
from diverge_sdk.wire.encode import json, tagged

from .accepting import Accepting

__all__ = ["Frame", "FRAME", "AcceptingVariant", "ErrorVariant", "encode", "decode"]


class AcceptingVariant(Strict):
    """The accept is open, under this identity. Tag `0`, then the
    `Accepting` as JSON."""

    accepting: Accepting


class ErrorVariant(Strict):
    """A failure: nothing is accepted. Tag `1`, then the error as JSON."""

    error: shared_error.Error


Frame = AcceptingVariant | ErrorVariant | Literal["already_open", "unsupported"]
"""An accept's one response, before the scope stays open: the identity
accepted under; the provider's error; `already_open` (tag `2`), an
accept already open on this connection, or under this identity on
another; or `unsupported` (tag `3`), a provider that relays no daemon
connections (no `connections` capability). The three that refuse are
sent first and alone, and the finish follows."""

FRAME: TypeAdapter[Frame] = TypeAdapter(Frame)

ACCEPTING = 0
ERROR = 1
ALREADY_OPEN = 2
UNSUPPORTED = 3


def encode(frame: Frame) -> bytes:
    """A tag, then the variant's own JSON, if it has any."""
    if isinstance(frame, AcceptingVariant):
        return tagged(ACCEPTING, json(frame.accepting))
    if isinstance(frame, ErrorVariant):
        return tagged(ERROR, shared_error.encode(frame.error))
    return tagged(ALREADY_OPEN if frame == "already_open" else UNSUPPORTED)


def decode(data: bytes) -> Frame:
    """A frame out of its payload: the tag, then the variant's JSON."""
    tag, rest = split_tag(data)
    if tag == ACCEPTING:
        return AcceptingVariant(accepting=parse(Accepting, rest))
    if tag == ERROR:
        return ErrorVariant(error=shared_error.decode(rest))
    if tag == ALREADY_OPEN:
        return "already_open"
    if tag == UNSUPPORTED:
        return "unsupported"
    raise DecodeError("unexpected_tag", tag)
