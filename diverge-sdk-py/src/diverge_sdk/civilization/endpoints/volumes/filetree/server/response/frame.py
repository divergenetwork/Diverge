"""What a server's response frame carries for a filetree."""

from __future__ import annotations

from typing import Literal

from pydantic import TypeAdapter

from diverge_sdk._model import Strict
from diverge_sdk.shared import error as shared_error
from diverge_sdk.shared.filetree.response.node import Directory, File, Node, Symlink, read_node, write_node
from diverge_sdk.wire.decode import DecodeError, split_tag
from diverge_sdk.wire.encode import tagged
from diverge_sdk.wire.postcard import PostcardError, Reader, Writer

__all__ = ["Frame", "FRAME", "Tree", "ErrorVariant", "encode", "decode"]


class Tree(Strict):
    """The tree: the entries beneath the path, each with everything beneath
    it. Tag `0`."""

    tree: list[Node]


class ErrorVariant(Strict):
    """A failure. Tag `5`.

    See `shared.error.Error` for why it says so little."""

    error: shared_error.Error


Frame = Tree | Literal["not_found"] | Literal["not_directory"] | Literal["held"] | Literal["forbidden"] | ErrorVariant
"""A filetree's answer: the tree, no volume is the one named, a file at
the path, the volume held, forbidden, or a failure.

A filetree is one question and one reply, so there is exactly one of
these per scope, before the finish that ends it. A payload leads with
one byte saying which — `0` for `Tree`, `1` for `NotFound`, `2` for
`NotDirectory`, `3` for `Held`, `4` for `Forbidden`, `5` for `Error` —
and the rest is that variant's own bytes: the tree in postcard for the
first, as the provider protocol's `volumes.filetree` carries one,
nothing for the bare answers, the error's JSON for the last.

# A snapshot, not a watch

The tree is the entries of the directory the path names, each with
everything beneath it, as the `Node`s of a snapshot, once: nothing
follows, no change is ever reported, and every directory in it has
`changes` `false`. A caller that wants to know what changed asks
again, and compares. The volume is walked at rest, as the provider
walks it; one that is held is answered so, and asked about again once
it is free.

# Answers, and one failure

`NotFound`, `NotDirectory`, `Held` are ANSWERS: the civilization looked, and
no volume is the one named or nothing is at the path, or what is there
is a file, or a running container has the volume or a download, an
upload or a transfer is on it, and in each case nothing was walked and
nothing is retried. An `Error` is the absence of an answer: the civilization
could not walk, for whatever reason it knows.

# Forbidden

`Forbidden` is an answer every endpoint has: the account the request
is served for — the connection's — or the tool the request came from
holds no grant allowing what the request asks over what it names, and
nothing changed. Where the answer is a stream it comes as an error
does: exactly one, with nothing before it, then the finish. Nothing is
retried. See `grant`.

# As JSON

For a client that prints what the civilization answered: the variant, snake
case, over its payload — `{"found":…}`, `{"error":…}` — and a bare
variant the string alone — `"not_found"`. The wire is the tag byte and
the payload, never this. The nodes inside are written tagged, as
`json` writes them: `{"tree":[{"type":"directory",…}]}`."""

FRAME: TypeAdapter[Frame] = TypeAdapter(Frame)


TREE = 0
NOT_FOUND = 1
NOT_DIRECTORY = 2
HELD = 3
FORBIDDEN = 4
ERROR = 5


def encode(frame: Frame) -> bytes:
    """A tag, then the variant's own bytes: the tree in postcard, as a
    filetree travels everywhere; nothing for a bare answer; the error's
    JSON for a failure."""
    if isinstance(frame, Tree):
        return tagged(TREE, Writer().seq(frame.tree, write_node).finish())
    if isinstance(frame, ErrorVariant):
        return tagged(ERROR, shared_error.encode(frame.error))
    if frame == "not_found":
        return tagged(NOT_FOUND)
    if frame == "not_directory":
        return tagged(NOT_DIRECTORY)
    if frame == "held":
        return tagged(HELD)
    return tagged(FORBIDDEN)


def decode(data: bytes) -> Frame:
    """A frame out of its payload: the tag, then the variant's own bytes,
    read as what the tag promised. A tree that will not read, or leaves
    bytes over, is the `body` error."""
    tag, rest = split_tag(data)
    if tag == TREE:
        return Tree(tree=_tree(rest))
    if tag == NOT_FOUND:
        return "not_found"
    if tag == NOT_DIRECTORY:
        return "not_directory"
    if tag == HELD:
        return "held"
    if tag == FORBIDDEN:
        return "forbidden"
    if tag == ERROR:
        return ErrorVariant(error=shared_error.decode(rest))
    raise DecodeError("unexpected_tag", tag)


def _tree(data: bytes) -> list[File | Directory | Symlink]:
    """The tree out of its postcard bytes: a sequence of nodes, the whole
    payload consumed."""
    reader = Reader(data)
    try:
        nodes = reader.seq(read_node)
        reader.end()
    except PostcardError as cause:
        raise DecodeError("body") from cause
    return nodes
