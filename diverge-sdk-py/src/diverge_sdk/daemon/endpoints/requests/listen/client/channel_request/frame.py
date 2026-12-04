"""What a client's channel request frame carries on a requests listen."""

from __future__ import annotations

from typing import Literal

from pydantic import TypeAdapter

from diverge_sdk._model import Strict
from diverge_sdk.wire import cancel
from diverge_sdk.wire.decode import DecodeError, parse, split_tag
from diverge_sdk.wire.encode import json, tagged

from .respond import Respond

__all__ = ["Frame", "FRAME", "RespondVariant", "CANCELS", "encode", "decode"]


class RespondVariant(Strict):
    """Answer a request. Tag `1`, then the `Respond` as JSON.

    Answered with exactly one `Delivery` — whether the answer was taken —
    then the finish."""

    respond: Respond


Frame = Literal["cancel"] | RespondVariant
"""What a client asks the daemon for while a listen is open.

A payload leads with one byte saying which, and the rest is that
variant's own bytes.

| tag | asks for |
|-----|----------|
| `0` | `Cancel` |
| `1` | `Respond` |"""

FRAME: TypeAdapter[Frame] = TypeAdapter(Frame)

CANCEL = 0
"""Tag for `cancel`: stop listening. Carries nothing, and it is the
scope's cancel, as `wire.cancel` states one: it needs no room, the
daemon acts on it where it arrives, and this channel is answered with a
bare finish. What follows is the scope's finish, and nothing else: an
answer still being given ends with the scope, with no finish of its
own. This is how a listen, which never ends on its own, is ended."""
RESPOND = 1
"""Tag for `respond`."""

CANCELS = cancel.scope(CANCEL)
"""What the request says of cancels: `cancel` ends its scope, and none
of its channels is cancelled apart from it."""


def encode(frame: Frame) -> bytes:
    """A tag, then the variant's own JSON, if it has any."""
    if isinstance(frame, RespondVariant):
        return tagged(RESPOND, json(frame.respond))
    return tagged(CANCEL)


def decode(data: bytes) -> Frame:
    """A frame out of its payload: the tag, then the variant's own JSON,
    parsed as what the tag promised."""
    tag, rest = split_tag(data)
    if tag == CANCEL:
        return "cancel"
    if tag == RESPOND:
        return RespondVariant(respond=parse(Respond, rest))
    raise DecodeError("unexpected_tag", tag)
