"""What a server's channel request frame carries for a FUSE mount."""

from __future__ import annotations

from pydantic import TypeAdapter

from diverge_sdk._model import Strict
from diverge_sdk.wire.decode import DecodeError
from diverge_sdk.wire.encode import tagged

from .path import Path
from .read import Read
from .rename import Rename
from .setattr import Setattr
from .truncate import Truncate
from .write import Write

__all__ = [
    "Frame",
    "FRAME",
    "ReadVariant",
    "WriteVariant",
    "List",
    "Remove",
    "RenameVariant",
    "Mkdir",
    "Stat",
    "TruncateVariant",
    "SetattrVariant",
    "encode",
    "decode",
]


class ReadVariant(Strict):
    """Read a piece of a file of the mount. Tag `0`. Every `read(2)` of
    the file, with its offset and size. See `fuse.read`."""

    read: Read


class WriteVariant(Strict):
    """Write a piece of a file of the mount, in place. Tag `1`. Every
    `write(2)` of the file, with its offset. See `fuse.write`."""

    write: Write


class List(Strict):
    """List a directory of the mount. Tag `2`. Every listing in a
    directory mount: names and kinds. See `fuse.list`."""

    list: Path


class Remove(Strict):
    """Remove a file or an empty directory of the mount. Tag `3`. See
    `fuse.remove`."""

    remove: Path


class RenameVariant(Strict):
    """Rename an entry within the mount. Tag `4`. See `fuse.rename`."""

    rename: Rename


class Mkdir(Strict):
    """Make a directory in the mount. Tag `5`. See `fuse.mkdir`."""

    mkdir: Path


class Stat(Strict):
    """What an entry of the mount is: kind, size, mode, owner, group and
    times. Tag `6`. Every attribute of a file mount, and every lookup
    and attribute of an entry in a directory mount: a `stat` costs
    fifty-seven bytes back, not the file. See `fuse.stat`."""

    stat: Path


class TruncateVariant(Strict):
    """Set a file of the mount to a length. Tag `7`. Every `truncate(2)`,
    `ftruncate(2)` and `O_TRUNC` open. See `fuse.truncate`."""

    truncate: Truncate


class SetattrVariant(Strict):
    """Set some of an entry's attributes. Tag `8`. Every `chmod(2)`,
    `chown(2)` and `utimensat(2)`. See `fuse.setattr`."""

    setattr: Setattr


Frame = ReadVariant | WriteVariant | List | Remove | RenameVariant | Mkdir | Stat | TruncateVariant | SetattrVariant
"""What a mount asks the server for, on behalf of the program using it.

A payload leads with one byte saying which, and the rest is that
variant's own bytes. No ask names the mount: the scope it rides is the
mount.

| tag | asks for | payload |
|-----|----------|---------|
| `0` | `ReadVariant` | `[path_len: u16 BE][path...][offset: u64 BE][length: u32 BE]` |
| `1` | `WriteVariant` | `[path_len: u16 BE][path...][offset: u64 BE][bytes...]` |
| `2` | `List` | `[path...]` |
| `3` | `Remove` | `[path...]` |
| `4` | `RenameVariant` | `[from_len: u16 BE][from...][to...]` |
| `5` | `Mkdir` | `[path...]` |
| `6` | `Stat` | `[path...]` |
| `7` | `TruncateVariant` | `[size: u64 BE][path...]` |
| `8` | `SetattrVariant` | `[attrs: 29 bytes][path...]` |

Where a path is the last thing in a payload it runs to the end; where
bytes, fixed fields or a second path follow it, it carries a length
prefix. The nine are the nine of `shared.containers.fuse`, and each is
answered with that module's own frame, one message and the finish;
what each MEANS (a file mount's empty path, the root that is never
removed or moved, whose refusal a refusal is) is stated there once.

Encoding fails one way: a path too long for its two-byte prefix, on the
three asks where a path has one, the shared `RequestEncodeError` of
kind `path_length`. Decoding fails four: no bytes (`DecodeError`
`empty`), a tag none of the nine is (`unexpected_tag`), fewer bytes than
the ask's fixed part promises (`RequestError("truncated")`), a path
that is not UTF-8 (`RequestError("path_utf8")`)."""

FRAME: TypeAdapter[Frame] = TypeAdapter(Frame)

_READ = 0
_WRITE = 1
_LIST = 2
_REMOVE = 3
_RENAME = 4
_MKDIR = 5
_STAT = 6
_TRUNCATE = 7
_SETATTR = 8


def encode(frame: Frame) -> bytes:
    """The tag, then the ask's own bytes."""
    if isinstance(frame, ReadVariant):
        return tagged(_READ, frame.read.encode())
    if isinstance(frame, WriteVariant):
        return tagged(_WRITE, frame.write.encode())
    if isinstance(frame, List):
        return tagged(_LIST, frame.list.encode())
    if isinstance(frame, Remove):
        return tagged(_REMOVE, frame.remove.encode())
    if isinstance(frame, RenameVariant):
        return tagged(_RENAME, frame.rename.encode())
    if isinstance(frame, Mkdir):
        return tagged(_MKDIR, frame.mkdir.encode())
    if isinstance(frame, Stat):
        return tagged(_STAT, frame.stat.encode())
    if isinstance(frame, TruncateVariant):
        return tagged(_TRUNCATE, frame.truncate.encode())
    return tagged(_SETATTR, frame.setattr.encode())


def decode(data: bytes) -> Frame:
    """An ask out of its payload."""
    if not data:
        raise DecodeError("empty")
    tag, rest = data[0], data[1:]
    if tag == _READ:
        return ReadVariant(read=Read.decode(rest))
    if tag == _WRITE:
        return WriteVariant(write=Write.decode(rest))
    if tag == _LIST:
        return List(list=Path.decode(rest))
    if tag == _REMOVE:
        return Remove(remove=Path.decode(rest))
    if tag == _RENAME:
        return RenameVariant(rename=Rename.decode(rest))
    if tag == _MKDIR:
        return Mkdir(mkdir=Path.decode(rest))
    if tag == _STAT:
        return Stat(stat=Path.decode(rest))
    if tag == _TRUNCATE:
        return TruncateVariant(truncate=Truncate.decode(rest))
    if tag == _SETATTR:
        return SetattrVariant(setattr=Setattr.decode(rest))
    raise DecodeError("unexpected_tag", tag)
