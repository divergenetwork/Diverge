"""What a server's channel response frame carries on a filetree
channel."""

from __future__ import annotations

from pydantic import TypeAdapter

from diverge_sdk._model import Strict
from diverge_sdk.shared import error as shared_error
from diverge_sdk.shared.filetree.response import frame as filetree_response
from diverge_sdk.wire.decode import DecodeError, split_tag
from diverge_sdk.wire.encode import tagged

__all__ = ["Frame", "FRAME", "Filetree", "ErrorVariant", "encode", "decode"]


class Filetree(Strict):
    """One change on the container's filesystem. Tag `0`.

    A `shared.filetree` stream over the container's own root (one
    snapshot, then one frame per change), which is the stream the
    proxy's `filesystem.tree` carries, relayed."""

    filetree: filetree_response.Frame


class ErrorVariant(Strict):
    """A failure. Tag `1`. See `shared.error.Error` for why it says so
    little."""

    error: shared_error.Error


Frame = Filetree | ErrorVariant
"""One change on the container's filesystem, or the news that the tree
cannot be watched.

A payload leads with one byte saying which (`0` for `Filetree`, `1` for
`ErrorVariant`) and the rest is that variant's own bytes: a filetree
frame is postcard's, and an error is JSON, because an arbitrary value
cannot come back out of postcard at all.

| the channel ends with | means |
|-----------------------|-------|
| frames, then a finish | the watch ended: the scope did, or the container |
| an error, then a finish | the tree could not be watched, or is no longer |

A snapshot comes first and may come again: see `shared.filetree` for
when."""

FRAME: TypeAdapter[Frame] = TypeAdapter(Frame)

_FILETREE = 0
_ERROR = 1


def encode(frame: Frame) -> bytes:
    """The tag, then the filetree frame's postcard or the error's JSON."""
    if isinstance(frame, Filetree):
        return tagged(_FILETREE, filetree_response.encode(frame.filetree))
    return tagged(_ERROR, shared_error.encode(frame.error))


def decode(data: bytes) -> Frame:
    """The frame out of its payload: an empty one, a tag that is
    neither, or a body that does not read is the `DecodeError`."""
    tag, rest = split_tag(data)
    if tag == _FILETREE:
        return Filetree(filetree=filetree_response.decode(rest))
    if tag == _ERROR:
        return ErrorVariant(error=shared_error.decode(rest))
    raise DecodeError("unexpected_tag", tag)
