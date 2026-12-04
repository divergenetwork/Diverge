"""A moment, as a stat carries one and a setattr sets one."""

from __future__ import annotations

import struct
from typing import Annotated

from pydantic import Field

from diverge_sdk._model import Model

from .error import ResponseError

__all__ = ["Time", "TIME_LEN", "encode_time", "decode_time"]


class Time(Model):
    """Seconds since the Unix epoch and nanoseconds into the second:
    twelve bytes, fixed, `[secs: u64 BE][nanos: u32 BE]`.

    Unsigned, so nothing predates 1970; nanoseconds, because a build
    tool that compares modification times compares them at the
    filesystem's own resolution, and a second would make two saves one."""

    secs: Annotated[int, Field(ge=0, le=0xFFFF_FFFF_FFFF_FFFF)] = 0
    """Whole seconds since the epoch."""
    nanos: Annotated[int, Field(ge=0, le=0xFFFF_FFFF)] = 0
    """Nanoseconds past them, below a billion."""


TIME_LEN = 8 + 4
"""A time's bytes."""


def encode_time(time: Time) -> bytes:
    """Twelve bytes, big-endian."""
    return struct.pack(">QI", time.secs, time.nanos)


def decode_time(data: bytes) -> tuple[Time, bytes]:
    """A time off the front of `data`, and what follows it."""
    if len(data) < TIME_LEN:
        raise ResponseError("truncated")
    secs, nanos = struct.unpack(">QI", data[:TIME_LEN])
    return Time(secs=secs, nanos=nanos), data[TIME_LEN:]
