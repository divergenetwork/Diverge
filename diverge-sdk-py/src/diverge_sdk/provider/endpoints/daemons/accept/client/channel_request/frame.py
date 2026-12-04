"""What the daemon opens on an accept: its half of a connection, and the
cancel."""

from __future__ import annotations

from typing import Literal

from pydantic import TypeAdapter

from diverge_sdk._model import Strict
from diverge_sdk.shared.containers.daemon.request import daemon
from diverge_sdk.wire import cancel
from diverge_sdk.wire.decode import DecodeError, split_tag
from diverge_sdk.wire.encode import tagged

__all__ = ["Frame", "FRAME", "Connection", "CANCELS", "encode", "decode"]


class Connection(Strict):
    """The daemon's own half of one connection, quoting the id the
    provider minted for it on the announcement. Tag `0`, then the id as
    four big-endian bytes. Opening it is taking the connection: what it
    is answered with from then on is the connector's client frames, one
    each, until the connector hangs up."""

    connection: daemon.Daemon


Frame = Connection | Literal["cancel"]
"""What the daemon opens on its accept scope: its half of a connection,
or `cancel`, tag `1`, carrying nothing, which ends the scope and every
connection relayed on it. The cancel needs no room, and the provider
acts on it where it arrives."""

FRAME: TypeAdapter[Frame] = TypeAdapter(Frame)

_CONNECTION = 0
_CANCEL = 1

CANCELS: cancel.Cancels = cancel.scope(_CANCEL)
"""What the request says of cancels (see `wire.cancel`): `cancel` ends
its scope, and none of its channels is cancelled apart from it."""


def encode(frame: Frame) -> bytes:
    """The tag, then the connection's id, or nothing for the cancel."""
    if isinstance(frame, Connection):
        return tagged(_CONNECTION, daemon.encode(frame.connection))
    return tagged(_CANCEL)


def decode(data: bytes) -> Frame:
    """A channel request out of its bytes: the tag, then the id of
    exactly four bytes (the `DaemonError` otherwise), or nothing."""
    tag, rest = split_tag(data)
    if tag == _CONNECTION:
        return Connection(connection=daemon.decode(rest))
    if tag == _CANCEL:
        return "cancel"
    raise DecodeError("unexpected_tag", tag)
