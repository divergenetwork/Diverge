"""What a server's response frame carries for a delete."""

from __future__ import annotations

from typing import Literal

from pydantic import TypeAdapter

from diverge_sdk._model import Model, Strict
from diverge_sdk.civilization import key
from diverge_sdk.shared import error as shared_error
from diverge_sdk.wire.decode import DecodeError, parse, split_tag
from diverge_sdk.wire.encode import json, tagged

__all__ = [
    "Frame",
    "FRAME",
    "InUse",
    "InUseVariant",
    "ErrorVariant",
    "DELETED",
    "NOT_FOUND",
    "IN_USE",
    "FORBIDDEN",
    "ERROR",
    "encode",
    "decode",
]

DELETED = 0
NOT_FOUND = 1
IN_USE = 2
FORBIDDEN = 3
ERROR = 4


class InUse(Model):
    """What follows the `in_use` tag, as JSON: `{"agents":[...]}`."""

    agents: list[key.Agent]
    """The agents that have it, in the order they came to: at least one."""


class InUseVariant(Strict):
    """The agents named here have the tool, by their declaring it or
    their records listing it; nothing changed. Tag `2`."""

    in_use: InUse


class ErrorVariant(Strict):
    """A failure. The tool is as it was. See
    `shared.error.Error` for why it says so little. Tag `4`."""

    error: shared_error.Error


Frame = Literal["deleted", "not_found", "forbidden"] | InUseVariant | ErrorVariant
"""A delete's answer: the tool is deleted, no tool is the one named, agents have
it, forbidden, or a failure.

One question and one reply, so there is exactly one of these per scope,
before the finish that ends it. A payload leads with one byte saying
which (`0` deleted, `1` not_found, `2` in_use, `3` forbidden, `4` error)
and only `in_use` and the error carry anything after it.

- `deleted`: The tool is deleted.
- `not_found`: No tool is the one named; nothing changed.
- `in_use`: The agents named here have the tool, by their declaring it or their records listing it; nothing changed.

`forbidden` is an answer every endpoint has: see `civilization.grant`. An
`error` is the absence of an answer: the civilization could not make the
change, for whatever reason it knows."""

FRAME: TypeAdapter[Frame] = TypeAdapter(Frame)


def encode(frame: Frame) -> bytes:
    """A tag, then the variant's own JSON, if it has any."""
    if isinstance(frame, ErrorVariant):
        return tagged(ERROR, shared_error.encode(frame.error))
    if isinstance(frame, InUseVariant):
        return tagged(IN_USE, json(frame.in_use))
    return tagged({"deleted": DELETED, "not_found": NOT_FOUND, "forbidden": FORBIDDEN}[frame])


def decode(data: bytes) -> Frame:
    """A frame out of its payload: the tag, then the variant's own JSON,
    parsed as what the tag promised."""
    tag, rest = split_tag(data)
    if tag == DELETED:
        return "deleted"
    if tag == NOT_FOUND:
        return "not_found"
    if tag == IN_USE:
        return InUseVariant(in_use=parse(InUse, rest))
    if tag == FORBIDDEN:
        return "forbidden"
    if tag == ERROR:
        return ErrorVariant(error=shared_error.decode(rest))
    raise DecodeError("unexpected_tag", tag)
