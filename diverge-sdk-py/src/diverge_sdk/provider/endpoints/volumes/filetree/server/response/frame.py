"""What a server's response frame carries for a volume filetree."""

from __future__ import annotations

from typing import Literal

from pydantic import TypeAdapter

from diverge_sdk._model import Strict
from diverge_sdk.shared import error as shared_error
from diverge_sdk.shared.filetree.response.node import Node, read_node, write_node
from diverge_sdk.wire import postcard
from diverge_sdk.wire.decode import DecodeError, split_tag
from diverge_sdk.wire.encode import tagged

from ..... import _postcard

__all__ = ["Frame", "FRAME", "Tree", "ErrorVariant", "encode", "decode"]


class Tree(Strict):
    """The subtree's entries, recursively, as `shared.filetree` states
    a node: as postcard, a count and each node. Tag `0`."""

    tree: list[Node]


class ErrorVariant(Strict):
    """A failure, in the provider's own words. Tag `5`. See
    `shared.error.Error` for why it says so little."""

    error: shared_error.Error


Frame = (
    Tree
    | Literal["mounted"]
    | Literal["fuse_served"]
    | Literal["held"]
    | Literal["unsupported"]
    | ErrorVariant
)
"""The tree, once, or why it was not walked. One frame, then the scope
finishes. Every directory in the tree has `changes` `false`: nothing
follows it.

On the wire one tag byte, then the variant's own bytes (the data
variant's own, the error as JSON, nothing for the rest):

- `0` `tree`:
- `1` `mounted`: The volume is mounted in a running container, and
  nothing was done; a caller stops the container and asks again.
- `2` `fuse_served`: A FUSE serve holds the volume, and nothing was
  done; a caller stops the FUSE serve and asks again.
- `3` `held`: Another operation (a stat, a read, a write, a filetree,
  an edit or a delete) has the volume to itself, and nothing was done; a
  caller waits for it to end and asks again.
- `4` `unsupported`: The provider keeps no volumes: no mode is among
  its capabilities, see `info`, and every volume endpoint answers this.
  Nothing was looked at.
- `5` `error`: A failure, in the provider's own words."""

FRAME: TypeAdapter[Frame] = TypeAdapter(Frame)

TREE = 0
MOUNTED = 1
FUSE_SERVED = 2
HELD = 3
UNSUPPORTED = 4
ERROR = 5

_Unit = Literal["mounted", "fuse_served", "held", "unsupported"]

_UNITS: dict[_Unit, int] = {
    "mounted": MOUNTED,
    "fuse_served": FUSE_SERVED,
    "held": HELD,
    "unsupported": UNSUPPORTED,
}


def _tree(reader: postcard.Reader) -> list[Node]:
    return reader.seq(read_node)


def encode(frame: Frame) -> bytes:
    """The tag, then the variant's own bytes."""
    if isinstance(frame, Tree):
        return _postcard.Writer().u8(TREE).seq(frame.tree, write_node).finish()
    if isinstance(frame, ErrorVariant):
        return tagged(ERROR, shared_error.encode(frame.error))
    return tagged(_UNITS[frame])


def decode(data: bytes) -> Frame:
    """A frame out of its payload: the tag, then the variant's own
    bytes; a tag that names no variant is `unexpected_tag`."""
    tag, rest = split_tag(data)
    if tag == TREE:
        return Tree(tree=_postcard.decode(rest, _tree))
    if tag == ERROR:
        return ErrorVariant(error=shared_error.decode(rest))
    for unit, value in _UNITS.items():
        if value == tag:
            return unit
    raise DecodeError("unexpected_tag", tag)
