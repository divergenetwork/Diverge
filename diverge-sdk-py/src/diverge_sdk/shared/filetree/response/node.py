"""One node of the filesystem tree."""

from __future__ import annotations

from typing import Annotated, Literal

from pydantic import Field, TypeAdapter

from diverge_sdk._model import Strict
from diverge_sdk.wire.postcard import PostcardError, Reader, Writer

__all__ = ["Node", "NODE", "File", "Directory", "Symlink", "write_node", "read_node"]

Time = Annotated[int, Field(ge=0, le=0xFFFF_FFFF_FFFF_FFFF)]


class File(Strict):
    """A regular file."""

    type: Literal["file"] = "file"
    name: str
    """Basename of this file."""
    size: Time | None
    """Size in bytes. `None` when the stat could not be read."""
    created_at: Time | None
    """Creation time (unix seconds), when the filesystem records a
    birth time. `None` where unsupported: this is display metadata and
    is never load-bearing."""
    modified_at: Time | None
    """Last-modified time (unix seconds). `None` when the stat could not
    be read."""


class Directory(Strict):
    """A directory, carrying its entries."""

    type: Literal["directory"] = "directory"
    name: str
    """Basename of this directory. The watched root has no node of its
    own: see `Root`."""
    created_at: Time | None
    """Creation time (unix seconds), when the filesystem records a
    birth time."""
    modified_at: Time | None
    """Last-modified time (unix seconds). A directory's mtime tracks
    entry add/remove, not changes within its children."""
    changes: bool
    """Whether changes beneath this directory stream.

    `True` is the ordinary case: what happens under it arrives as
    deltas. `False` is a directory the source could not watch (a watch
    limit reached, a corner it was refused) and with it everything
    beneath, files included: what is here is what the walk found,
    nothing under it will be reported until the next `Snapshot`, and a
    consumer should treat it as possibly stale."""
    children: list[Node]
    """This directory's entries. An empty directory carries an empty
    list: this member is never absent."""


class Symlink(Strict):
    """A symbolic link: the link itself, never its target."""

    type: Literal["symlink"] = "symlink"
    name: str
    """Basename of this link."""
    path: list[str]
    """The link's target, as path components ALWAYS RELATIVE TO THE
    FILETREE ROOT: the same frame of reference as a frame's `path`.
    Addressable is not the same as resolved: the link is never
    followed, and the components may name a node that does not exist
    (an ordinary dangling link)."""
    created_at: Time | None
    """Creation time (unix seconds), when the filesystem records a
    birth time."""
    modified_at: Time | None
    """Last-modified time (unix seconds)."""


Node = Annotated[File | Directory | Symlink, Field(discriminator="type")]
"""One node of the filesystem tree, in its JSON form: tagged by
`type`, snake case.

A `Directory` carries its children inline; `File` and `Symlink` are
leaves. A symlink is the link ITSELF and is never followed, so a
dangling or looping link is a leaf rather than an error or an infinite
tree. Every variant carries `name` (the basename, never a path) plus
`created_at` and `modified_at`, unsigned unix seconds, `None` where the
filesystem did not say.

On the wire a node is postcard, which writes the variant's INDEX
(file 0, directory 1, symlink 2) and the members in declaration order,
with no names. Variant ORDER is part of the wire format: new variants
go on the END."""

Directory.model_rebuild()

NODE: TypeAdapter[File | Directory | Symlink] = TypeAdapter(Node)

FILE = 0
DIRECTORY = 1
SYMLINK = 2


def _time(writer: Writer, value: int) -> None:
    writer.varint(value)


def _string(writer: Writer, value: str) -> None:
    writer.string(value)


def write_node(writer: Writer, node: File | Directory | Symlink) -> None:
    """Write one node, postcard."""
    if isinstance(node, File):
        writer.varint(FILE).string(node.name).option(node.size, _time).option(node.created_at, _time).option(
            node.modified_at, _time
        )
    elif isinstance(node, Directory):
        writer.varint(DIRECTORY).string(node.name).option(node.created_at, _time).option(
            node.modified_at, _time
        ).bool(node.changes).seq(node.children, write_node)
    else:
        writer.varint(SYMLINK).string(node.name).seq(node.path, _string).option(node.created_at, _time).option(
            node.modified_at, _time
        )


def read_node(reader: Reader) -> File | Directory | Symlink:
    """Read one node, postcard. An index past two is a `PostcardError`."""
    index = reader.varint()
    if index == FILE:
        return File(
            name=reader.string(),
            size=reader.option(Reader.varint),
            created_at=reader.option(Reader.varint),
            modified_at=reader.option(Reader.varint),
        )
    if index == DIRECTORY:
        return Directory(
            name=reader.string(),
            created_at=reader.option(Reader.varint),
            modified_at=reader.option(Reader.varint),
            changes=reader.bool(),
            children=reader.seq(read_node),
        )
    if index == SYMLINK:
        return Symlink(
            name=reader.string(),
            path=reader.seq(Reader.string),
            created_at=reader.option(Reader.varint),
            modified_at=reader.option(Reader.varint),
        )
    raise PostcardError("varint")
