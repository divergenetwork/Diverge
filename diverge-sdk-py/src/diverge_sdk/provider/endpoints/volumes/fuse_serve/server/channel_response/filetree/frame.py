"""What the provider answers on a FUSE serve's filetree channel."""

from __future__ import annotations

from pydantic import TypeAdapter

from diverge_sdk._model import Strict
from diverge_sdk.shared import error as shared_error
from diverge_sdk.shared.filetree.response import frame as filetree
from diverge_sdk.wire.decode import DecodeError, split_tag
from diverge_sdk.wire.encode import tagged

__all__ = ["Frame", "FRAME", "Filetree", "ErrorVariant", "encode", "decode"]


class Filetree(Strict):
    """One frame of the volume's tree as served: a snapshot, or a change.
    As `shared.filetree` states it, postcard. Tag `0`."""

    filetree: filetree.Frame


class ErrorVariant(Strict):
    """The tree could not be watched: the stream's last frame. Tag
    `1`."""

    error: shared_error.Error


Frame = Filetree | ErrorVariant
"""One frame of a FUSE serve's filetree stream: the volume's tree as
served (a snapshot first, then every change the serve makes) until the
scope ends, or the error that ends it. A payload leads with one byte,
`0` filetree, `1` error, then the frame's postcard or the error's
JSON."""

FRAME: TypeAdapter[Frame] = TypeAdapter(Frame)

FILETREE = 0
ERROR = 1


def encode(frame: Frame) -> bytes:
    """The tag, then the frame's own bytes."""
    if isinstance(frame, Filetree):
        return tagged(FILETREE, filetree.encode(frame.filetree))
    return tagged(ERROR, shared_error.encode(frame.error))


def decode(data: bytes) -> Frame:
    """A frame out of its payload: the tag, then the frame's own
    bytes."""
    tag, rest = split_tag(data)
    if tag == FILETREE:
        return Filetree(filetree=filetree.decode(rest))
    if tag == ERROR:
        return ErrorVariant(error=shared_error.decode(rest))
    raise DecodeError("unexpected_tag", tag)
