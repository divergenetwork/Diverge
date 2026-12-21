"""What a server's response frame carries for a generation request."""

from __future__ import annotations

from typing import Literal

from pydantic import TypeAdapter

from diverge_sdk._model import Model, Strict
from diverge_sdk.wire.decode import DecodeError, parse, split_tag
from diverge_sdk.wire.encode import json, tagged

from ...generation import Generation

__all__ = ["Stale", "StaleVariant", "Frame", "FRAME", "encode", "decode"]


class Stale(Model):
    """What a stale statement is answered with: the identity's
    generation, which the one stated is less than:
    `{"generation":"1766200000000000"}`."""

    generation: Generation
    """The identity's generation: the greatest any of its connections is
    in."""


class StaleVariant(Strict):
    """The generation stated is less than the identity's. Tag `1`. Sent
    first and alone; the finish follows it, and the provider ends the
    connection."""

    stale: Stale


Frame = Literal["current"] | StaleVariant
"""A generation request's answer: taken, or stale.

A payload leads with one byte saying which (`0` for `current`, `1` for
`stale`) and the rest is nothing for `current`, or the `Stale` as JSON.
`current` is the generation stated taken: it carries nothing, is sent
first and alone, and the finish follows it.

| the scope | means |
|-----------|-------|
| current, then a finish | the connection is in the generation it stated, which is the identity's; every connection of the identity in a lesser one is ended |
| stale, then a finish | the identity's generation is greater; the provider ends the connection |"""

FRAME: TypeAdapter[Frame] = TypeAdapter(Frame)

CURRENT = 0
STALE = 1


def encode(frame: Frame) -> bytes:
    """The tag alone, or the tag, then the `Stale` as JSON."""
    if isinstance(frame, StaleVariant):
        return tagged(STALE, json(frame.stale))
    return tagged(CURRENT)


def decode(data: bytes) -> Frame:
    """A frame out of its payload: the tag, then the `Stale`'s JSON
    where it is `stale`. A tag that is neither of this frame's two is
    `unexpected_tag`."""
    tag, rest = split_tag(data)
    if tag == CURRENT:
        return "current"
    if tag == STALE:
        return StaleVariant(stale=parse(Stale, rest))
    raise DecodeError("unexpected_tag", tag)
