"""Which attributes to set, and to what."""

from __future__ import annotations

import struct
from typing import Annotated

from pydantic import Field

from diverge_sdk._model import Model

from ..error import RequestError, ResponseError
from ..time import TIME_LEN, Time, decode_time, encode_time

__all__ = ["Attrs", "ATTRS_LEN", "encode_attrs", "decode_attrs"]

U32 = Annotated[int, Field(ge=0, le=0xFFFF_FFFF)]

ATTRS_LEN = 1 + 4 + 4 + 4 + 2 * TIME_LEN
"""The bytes the attributes occupy: thirty-seven."""

_MODE = 1 << 0
_UID = 1 << 1
_GID = 1 << 2
_ATIME = 1 << 3
_MTIME = 1 << 4


class Attrs(Model):
    """The attributes a setattr may change, each set or left: the mode,
    the owner, the group, the access time and the modification time.
    The change time is not here: it is the caller's to stamp when
    anything else changes.

    `[set: u8][mode: u32 BE][uid: u32 BE][gid: u32 BE][atime][mtime]`:
    thirty-seven bytes, fixed, a flags byte saying which fields are set
    (bit `0` the mode, `1` the owner, `2` the group, `3` the access
    time, `4` the modification time) and every field's bytes whether
    set or not, zero when not. Fixed rather than optional so a path may
    follow and run to the end."""

    mode: U32 | None = None
    """The permission bits, `0o644` and the like."""
    uid: U32 | None = None
    """The owner's id."""
    gid: U32 | None = None
    """The group's id."""
    atime: Time | None = None
    """When the entry was last read."""
    mtime: Time | None = None
    """When the entry's content last changed."""

    def is_empty(self) -> bool:
        """Whether nothing is set."""
        return self.mode is None and self.uid is None and self.gid is None and self.atime is None and self.mtime is None


def encode_attrs(attrs: Attrs) -> bytes:
    """The thirty-seven bytes."""
    flags = (
        (0 if attrs.mode is None else _MODE)
        | (0 if attrs.uid is None else _UID)
        | (0 if attrs.gid is None else _GID)
        | (0 if attrs.atime is None else _ATIME)
        | (0 if attrs.mtime is None else _MTIME)
    )
    return (
        struct.pack(">BIII", flags, attrs.mode or 0, attrs.uid or 0, attrs.gid or 0)
        + encode_time(attrs.atime or Time())
        + encode_time(attrs.mtime or Time())
    )


def decode_attrs(data: bytes) -> tuple[Attrs, bytes]:
    """The thirty-seven bytes off the front: the attributes, then the
    rest. Too few is `RequestError("truncated")`."""
    if len(data) < ATTRS_LEN:
        raise RequestError("truncated")
    flags, mode, uid, gid = struct.unpack(">BIII", data[:13])
    try:
        atime, rest = decode_time(data[13:])
        mtime, rest = decode_time(rest)
    except ResponseError as cause:
        raise RequestError("truncated") from cause
    return (
        Attrs(
            mode=mode if flags & _MODE else None,
            uid=uid if flags & _UID else None,
            gid=gid if flags & _GID else None,
            atime=atime if flags & _ATIME else None,
            mtime=mtime if flags & _MTIME else None,
        ),
        rest,
    )
