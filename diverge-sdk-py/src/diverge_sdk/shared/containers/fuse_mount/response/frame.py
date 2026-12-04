"""What a server's response frame carries for a FUSE mount made while a
container runs."""

from __future__ import annotations

from typing import Literal

from pydantic import TypeAdapter

from diverge_sdk._model import Strict
from diverge_sdk.shared import error as shared_error
from diverge_sdk.wire.decode import DecodeError, split_tag
from diverge_sdk.wire.encode import tagged

__all__ = ["Frame", "FRAME", "ErrorVariant", "MOUNTED", "OVERLAPS", "TAKEN", "ERROR", "encode", "decode"]

MOUNTED = 0
"""Tag for `"mounted"`."""
OVERLAPS = 1
"""Tag for `"overlaps"`."""
TAKEN = 2
"""Tag for `"taken"`."""
ERROR = 3
"""Tag for `ErrorVariant`."""


class ErrorVariant(Strict):
    """The proxy did not make the mount: its error, verbatim. Tag `3`.
    Nothing is mounted."""

    error: shared_error.Error


Frame = Literal["mounted", "overlaps", "taken"] | ErrorVariant
"""Whether the mount the caller asked for while the container runs is
made. A payload leads with one byte saying which (`0` `"mounted"`, `1`
`"overlaps"`, `2` `"taken"`, `3` `ErrorVariant`) and only the error
carries anything after it.

- `"mounted"`: the mount is made and serving at the path; every ask of
  the id follows.
- `"overlaps"`: the path is a mount's the container holds, lies inside
  one, or holds one; nothing is mounted.
- `"taken"`: the id is one the container holds a FUSE mount under;
  nothing is mounted.

The provider sends exactly one of these on the channel and finishes it.
As JSON, for a client that prints it: `"mounted"`, `"overlaps"`,
`"taken"`, `{"error":...}`."""

FRAME: TypeAdapter[Literal["mounted", "overlaps", "taken"] | ErrorVariant] = TypeAdapter(Frame)


def encode(frame: Literal["mounted", "overlaps", "taken"] | ErrorVariant) -> bytes:
    """A tag, and, for the error alone, that variant's own JSON."""
    if isinstance(frame, ErrorVariant):
        return tagged(ERROR, shared_error.encode(frame.error))
    return tagged(MOUNTED if frame == "mounted" else OVERLAPS if frame == "overlaps" else TAKEN)


def decode(data: bytes) -> Literal["mounted", "overlaps", "taken"] | ErrorVariant:
    """A frame out of its payload."""
    tag, rest = split_tag(data)
    if tag == MOUNTED:
        return "mounted"
    if tag == OVERLAPS:
        return "overlaps"
    if tag == TAKEN:
        return "taken"
    if tag == ERROR:
        return ErrorVariant(error=shared_error.decode(rest))
    raise DecodeError("unexpected_tag", tag)
