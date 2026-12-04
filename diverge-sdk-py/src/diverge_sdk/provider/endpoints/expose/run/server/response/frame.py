"""What a server's response frame carries for an expose run."""

from __future__ import annotations

from typing import Literal

from pydantic import TypeAdapter

from diverge_sdk._model import Strict
from diverge_sdk.shared import error as shared_error
from diverge_sdk.wire.decode import DecodeError, split_tag
from diverge_sdk.wire.encode import tagged

__all__ = ["Frame", "FRAME", "ErrorVariant", "EXPOSED", "ERROR", "UNSUPPORTED", "ALREADY_EXPOSED", "encode", "decode"]


class ErrorVariant(Strict):
    """A refusal in the provider's words. Tag `1`. Sent first and alone,
    and the finish follows it: nothing is exposed. `{"kind":"invalid"}`
    for a path that is not valid."""

    error: shared_error.Error


Frame = Literal["exposed"] | ErrorVariant | Literal["unsupported", "already_exposed"]
"""An expose run's answer: the path exposed, and then nothing for as long
as the scope lives; or a refusal.

A payload leads with one byte saying which (`0` for `exposed`, `1` for
`error`, `2` for `unsupported`, `3` for `already_exposed`) and the rest
is the error's JSON for `error`, and nothing for the others.
`unsupported`: the provider does not state the `expose` capability.
`already_exposed`: the caller's identity exposes this path already, on
this connection or on another, and the exposure that is open is not
changed. Each refusal is sent first and alone, and the finish follows
it.

| the scope | means |
|-----------|-------|
| exposed, then nothing, and stays open | the path is exposed; every request to it is forwarded |
| unsupported, then a finish | it is not: the provider does not expose |
| already exposed, then a finish | it is not: the caller's identity exposes that path already |
| an error, then a finish | it is not: the path is not valid |
| a finish, after exposed | the exposure is over: the cancel, or the connection |"""

FRAME: TypeAdapter[Frame] = TypeAdapter(Frame)

EXPOSED = 0
ERROR = 1
UNSUPPORTED = 2
ALREADY_EXPOSED = 3


def encode(frame: Frame) -> bytes:
    """The tag, then the error's JSON for `error`, nothing for the
    rest."""
    if isinstance(frame, ErrorVariant):
        return tagged(ERROR, shared_error.encode(frame.error))
    if frame == "exposed":
        return tagged(EXPOSED)
    if frame == "unsupported":
        return tagged(UNSUPPORTED)
    return tagged(ALREADY_EXPOSED)


def decode(data: bytes) -> Frame:
    """A frame out of its payload."""
    tag, rest = split_tag(data)
    if tag == EXPOSED:
        return "exposed"
    if tag == ERROR:
        return ErrorVariant(error=shared_error.decode(rest))
    if tag == UNSUPPORTED:
        return "unsupported"
    if tag == ALREADY_EXPOSED:
        return "already_exposed"
    raise DecodeError("unexpected_tag", tag)
