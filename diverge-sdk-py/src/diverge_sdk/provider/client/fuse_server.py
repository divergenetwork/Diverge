"""The files and directories a caller serves live into a container."""

from __future__ import annotations

import builtins
from typing import Protocol

from diverge_sdk.shared.containers.fuse.ack.refused import Refused
from diverge_sdk.shared.containers.fuse.listed import Listed
from diverge_sdk.shared.containers.fuse.setattr.attrs import Attrs
from diverge_sdk.shared.containers.fuse.stat.stat import Stat

__all__ = ["FuseServer", "Listed"]


class FuseServer(Protocol):
    """The caller's side of `shared.containers.fuse`: what stands behind
    every `FuseMount` the caller named, answered by the mount's id and an
    entry's path relative to the mount root, empty for a file mount and
    for a directory mount's root.

    Nothing is buffered. A `read` is one piece at an offset, a `write`
    lands one piece in place, a `truncate` sets the length, and the
    caller's storage changes as the asks arrive: a program's `write(2)`
    is this call, not a close later. What an entry IS is a `stat`:
    fifty-seven bytes, the kind, the size, the mode, the owner, the group
    and the times, asked far more often than the bytes (on every
    `stat(2)`, every path component, every attribute) so it must not cost
    them; `setattr` changes the ones a program may.

    An exception raised by a `read`, a `list` or a `stat` is the text the
    wire's error carries: its `str`, the Rust's `Err(String)`. `None`
    from `read` and from `stat` is a file the caller holds nothing for
    yet (it reads as empty, and the first write makes it), or an entry
    that is not there; from `list` it is no such directory. A mutation
    returns `None` when made, or a `Refused`: `"read_only"` when the
    volume behind the mount is read only, so the program sees a read-only
    filesystem, or the error in words; one that raises refuses with its
    words. A caller that wants a mount unchangeable answers every
    mutation for its id with the error: nothing else refuses one on its
    behalf."""

    async def stat(self, id: str, path: str) -> Stat | None:
        """What the entry is, how long, whose, with what mode, and when;
        or `None` for one not held."""
        ...

    async def read(self, id: str, path: str, offset: int, length: int) -> bytes | None:
        """At most `length` bytes of the file from `offset` (fewer at the
        end, none at or past it) or `None` for a file not held."""
        ...

    async def write(self, id: str, path: str, offset: int, bytes: bytes) -> Refused | None:
        """The piece landed in place at `offset`; the file made if absent
        and extended with zeros to the offset if short."""
        ...

    async def truncate(self, id: str, path: str, size: int) -> Refused | None:
        """The file set to `size` bytes, cut or extended with zeros; made
        if absent."""
        ...

    async def setattr(self, id: str, path: str, attrs: Attrs) -> Refused | None:
        """The attributes set that `attrs` sets, the rest left; a caller
        with no owners to speak of answers ok and keeps what it has."""
        ...

    async def list(self, id: str, path: str) -> builtins.list[Listed] | None:
        """The directory's entries (names and kinds) or `None` for no such
        directory."""
        ...

    async def remove(self, id: str, path: str) -> Refused | None:
        """A file or an empty directory, removed; a non-empty directory is
        the caller's to refuse."""
        ...

    async def rename(self, id: str, from_: str, to: str) -> Refused | None:
        """An entry moved within the mount, replacing a file at `to`; a
        directory at `to` is the caller's to refuse. `from_` is the
        Rust's `from`, a Python keyword."""
        ...

    async def mkdir(self, id: str, path: str) -> Refused | None:
        """A directory made under an existing one."""
        ...
