"""Naming a connection."""

from __future__ import annotations

from typing import Annotated

from pydantic import Field

from diverge_sdk._model import Model
from diverge_sdk.wire.decode import DecodeError

__all__ = ["Postgres", "encode", "decode"]

_CONNECTION_ID_LEN = 4
"""The bytes a connection id occupies."""


class Postgres(Model):
    """Which connection a channel is one half of.

    The provider opens its half carrying this with an id it minted, and
    the caller opens the other half quoting the same id. That is the
    whole of the correlation: a caller with several connections in
    flight learns which one it is being asked to feed. The id is the
    provider's to choose and to keep unique among the connections it
    has open in this scope; reusing one after both channels have
    finished is fine. Not the channel it arrived on, because channels
    are numbered per SENDER, and an id invented for the connection
    belongs to neither channel, which is what makes it readable on both
    sides."""

    connection_id: Annotated[int, Field(ge=0, le=0xFFFF_FFFF)] = 0
    """The connection, by the id minted for it."""


def encode(value: Postgres) -> bytes:
    """Four big-endian bytes. No serialization, because a fixed-width
    integer does not need one."""
    return value.connection_id.to_bytes(_CONNECTION_ID_LEN, "big")


def decode(data: bytes) -> Postgres:
    """Exactly four bytes, or the `body` error: a postgres connection request of
    any other length."""
    if len(data) != _CONNECTION_ID_LEN:
        raise DecodeError("body")
    return Postgres(connection_id=int.from_bytes(data, "big"))
