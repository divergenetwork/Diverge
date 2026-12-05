"""Opening a connection: which one, and to which database."""

from __future__ import annotations

from typing import Annotated, Literal

from pydantic import Field

from diverge_sdk._model import Model
from diverge_sdk.container_proxy.inside.postgres import Database
from diverge_sdk.wire.decode import DecodeError

__all__ = ["Connect", "ConnectError", "encode_connect", "decode_connect"]

_CONNECT_LEN = 5
"""The bytes a connect occupies: the id's four, the database's one."""

_DATABASE_BYTES: tuple[Database, ...] = ("instance", "template", "image")
"""The database's byte, by index: `0` `instance`, `1` `template`, `2`
`image`."""


class ConnectError(DecodeError):
    """A postgres connect request that could not be read. A `DecodeError`
    of kind `body`, with one of two reasons in `reason`: `length`, a
    payload that was not five bytes, carrying however many there were in
    `value`; or `database`, a database byte that is none of the three,
    carrying the byte in `value`."""

    reason: Literal["length", "database"]
    """Which of the two ways it failed."""

    value: int
    """How many bytes there were (`length`), or the database byte
    (`database`)."""

    def __init__(self, reason: Literal["length", "database"], value: int) -> None:
        super().__init__("body")
        if reason == "length":
            message = f"postgres connect request is {value} bytes, not {_CONNECT_LEN}"
        else:
            message = f"postgres connect request names database {value}, which is none of 0, 1, 2"
        self.args = (message,)
        self.reason = reason
        self.value = value


class Connect(Model):
    """The opening half of a connection: the id it is called by, and the
    database it reaches.

    The party that opens the first half carries this (the proxy to its
    server, the provider to its caller) with an id it minted and the
    database the container's driver chose by the port it dialed; the
    other half quotes the id alone, as a `Postgres`. The database rides
    the opening half because nothing past the proxy reads a byte of the
    connection either: the port was the only place the container said
    which database it meant, and this is that choice carried out."""

    connection_id: Annotated[int, Field(ge=0, le=0xFFFF_FFFF)]
    """What this connection is called, chosen by the party that opened
    it."""

    database: Database
    """Which of the container's databases the connection reaches."""


def encode_connect(value: Connect) -> bytes:
    """The id's four big-endian bytes, then the database's one. Named for
    the type, because its module is flattened beside `Postgres`'s."""
    return value.connection_id.to_bytes(4, "big") + bytes((_DATABASE_BYTES.index(value.database),))


def decode_connect(data: bytes) -> Connect:
    """Exactly five bytes, the database byte one of the three, or the
    `ConnectError`."""
    if len(data) != _CONNECT_LEN:
        raise ConnectError("length", len(data))
    if data[4] >= len(_DATABASE_BYTES):
        raise ConnectError("database", data[4])
    return Connect(connection_id=int.from_bytes(data[:4], "big"), database=_DATABASE_BYTES[data[4]])
