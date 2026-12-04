"""What an entry is: its kind, its size, and the six the kernel asks for
beside them."""

from __future__ import annotations

import struct
from typing import Annotated

from pydantic import Field

from diverge_sdk._model import Model

from ..entry import Kind, kind_byte, kind_of
from ..error import ResponseError
from ..time import TIME_LEN, Time, decode_time, encode_time

__all__ = ["Stat", "STAT_LEN", "encode_stat", "decode_stat"]

U32 = Annotated[int, Field(ge=0, le=0xFFFF_FFFF)]

STAT_LEN = 1 + 8 + 4 + 4 + 4 + 3 * TIME_LEN
"""The bytes a stat occupies: fifty-seven."""


class Stat(Model):
    """An entry's attributes, as a `stat` answers them:
    `[kind: u8][size: u64 BE][mode: u32 BE][uid: u32 BE][gid: u32 BE]
    [atime][mtime][ctime]`.

    Fifty-seven bytes, fixed: everything a `stat(2)` on the mount needs
    that the proxy does not answer itself. The size is the file's byte
    length, and `0` for a directory. The mode is the permission bits
    alone, `0o644` and the like, never the kind: the kind is its own
    byte. The owner and the group are ids as the caller's storage holds
    them, and the three times are `Time`s: last access, last
    modification, last change of the attributes themselves."""

    kind: Kind
    """File or directory."""
    size: Annotated[int, Field(ge=0, le=0xFFFF_FFFF_FFFF_FFFF)]
    """The file's length in bytes; `0` for a directory."""
    mode: U32
    """The permission bits, `0o644` and the like."""
    uid: U32
    """The owner's id."""
    gid: U32
    """The group's id."""
    atime: Time
    """When the entry was last read."""
    mtime: Time
    """When the entry's content last changed."""
    ctime: Time
    """When the entry's attributes last changed."""


def encode_stat(stat: Stat) -> bytes:
    """The fifty-seven bytes."""
    return (
        struct.pack(">BQIII", kind_byte(stat.kind), stat.size, stat.mode, stat.uid, stat.gid)
        + encode_time(stat.atime)
        + encode_time(stat.mtime)
        + encode_time(stat.ctime)
    )


def decode_stat(data: bytes) -> tuple[Stat, bytes]:
    """The fifty-seven bytes off the front: the stat, then the rest."""
    if len(data) < STAT_LEN:
        raise ResponseError("truncated")
    kind = kind_of(data[0])
    size, mode, uid, gid = struct.unpack(">QIII", data[1:21])
    atime, rest = decode_time(data[21:])
    mtime, rest = decode_time(rest)
    ctime, rest = decode_time(rest)
    return Stat(kind=kind, size=size, mode=mode, uid=uid, gid=gid, atime=atime, mtime=mtime, ctime=ctime), rest
