"""What a server's response frame carries for an edit."""

from __future__ import annotations

from typing import Literal

from pydantic import TypeAdapter

from diverge_sdk._model import Strict
from diverge_sdk.shared import error as shared_error
from diverge_sdk.wire.decode import DecodeError, split_tag
from diverge_sdk.wire.encode import tagged

__all__ = ["Frame", "FRAME", "ErrorVariant", "encode", "decode"]


class ErrorVariant(Strict):
    """A failure. Tag `5`: nothing changed. See `shared.error.Error`
    for why it says so little."""

    error: shared_error.Error


Frame = Literal["edited", "not_found", "active", "in_use", "forbidden"] | ErrorVariant
"""An edit's answer: the tool is as the request states, no tool is the one
named, the tool is active, the name is another's, forbidden, or a
failure.

One question and one reply, so there is exactly one of these per scope,
before the finish that ends it. A payload leads with one byte saying
which (`0` edited, `1` not_found, `2` active, `3` in_use, `4` forbidden,
`5` error) and only the error carries anything after it.

`not_found`, `active` and `in_use` are ANSWERS: the daemon looked, and
no tool of the caller's is the one named, or one is and its container is
running while the result differs in anything but FUSE mounts added, or
the name requested is another's (a standalone or a connected tool's), and in each case nothing changed and
nothing is retried. An `error` is the absence of an answer: the daemon
could not make the change, and the tool is as it was. The request is
applied whole or not at all. `forbidden` is an answer every endpoint has
(see `daemon.grant`). As JSON: `"edited"`, `"not_found"`, `"active"`,
`"in_use"`, `"forbidden"`, `{"error":...}`."""

FRAME: TypeAdapter[Frame] = TypeAdapter(Frame)

EDITED = 0
NOT_FOUND = 1
ACTIVE = 2
IN_USE = 3
FORBIDDEN = 4
ERROR = 5


def encode(frame: Frame) -> bytes:
    """A tag, and, for the error alone, that variant's own JSON."""
    if isinstance(frame, ErrorVariant):
        return tagged(ERROR, shared_error.encode(frame.error))
    if frame == "edited":
        return tagged(EDITED)
    if frame == "not_found":
        return tagged(NOT_FOUND)
    if frame == "active":
        return tagged(ACTIVE)
    if frame == "in_use":
        return tagged(IN_USE)
    if frame == "forbidden":
        return tagged(FORBIDDEN)
    raise ValueError(f"not a frame: {frame!r}")


def decode(data: bytes) -> Frame:
    """A frame out of its payload: the tag, then, for the error, its
    JSON."""
    tag, rest = split_tag(data)
    if tag == EDITED:
        return "edited"
    if tag == NOT_FOUND:
        return "not_found"
    if tag == ACTIVE:
        return "active"
    if tag == IN_USE:
        return "in_use"
    if tag == FORBIDDEN:
        return "forbidden"
    if tag == ERROR:
        return ErrorVariant(error=shared_error.decode(rest))
    raise DecodeError("unexpected_tag", tag)
