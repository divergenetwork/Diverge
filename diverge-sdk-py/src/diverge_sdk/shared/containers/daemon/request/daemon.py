"""Which daemon connection a channel belongs to."""

from __future__ import annotations

from typing import Annotated

from pydantic import Field

from diverge_sdk._model import Model
from diverge_sdk.wire.decode import DecodeError

__all__ = ["Daemon", "DaemonError", "encode", "decode"]

_CONNECTION_ID_LEN = 4
"""The bytes a connection id occupies."""


class DaemonError(DecodeError):
    """A daemon connection ask that could not be read: a payload that was not four bytes,
    carrying however many there were. A `DecodeError` of kind `body`."""

    length: int
    """How many bytes there were."""

    def __init__(self, length: int) -> None:
        super().__init__("body")
        self.args = (f"daemon connection ask is {length} bytes, not 4",)
        self.length = length


class Daemon(Model):
    """One daemon connection, by the id the proxy minted when the program
    dialed `/daemon`: what both halves of the pair carry, and the only
    thing that ties them together. See `containers.daemon` for the pair.

    Four bytes, the id big-endian, and nothing else: the id is unique
    among the connections the proxy has announced and the caller has
    not finished, and the proxy does not reuse one while either half is
    open."""

    connection_id: Annotated[int, Field(ge=0, le=0xFFFF_FFFF)] = 0
    """The connection, by the id minted for it."""


def encode(value: Daemon) -> bytes:
    """Four big-endian bytes. No serialization, because a fixed-width
    integer does not need one."""
    return value.connection_id.to_bytes(_CONNECTION_ID_LEN, "big")


def decode(data: bytes) -> Daemon:
    """Exactly four bytes, or the `DaemonError`."""
    if len(data) != _CONNECTION_ID_LEN:
        raise DaemonError(len(data))
    return Daemon(connection_id=int.from_bytes(data, "big"))
