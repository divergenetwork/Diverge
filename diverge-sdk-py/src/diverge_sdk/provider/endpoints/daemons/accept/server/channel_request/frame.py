"""What the provider opens on an accept: one channel per connection."""

from __future__ import annotations

from typing import TypeAlias

from diverge_sdk.shared.daemons.connection import Connection
from diverge_sdk.wire.decode import parse
from diverge_sdk.wire.encode import json

__all__ = ["Frame", "encode", "decode"]

Frame: TypeAlias = Connection
"""A connector arriving: the provider's half of one connection, opened
on the accept scope, carrying the connection's id and who the connector
is (`shared.daemons.Connection`) as JSON, with no tag. The daemon
declines by finishing it with nothing; it takes it by opening its own
half quoting the id, and answers this one with its server frames."""


def encode(frame: Frame) -> bytes:
    """The connection as JSON."""
    return json(frame)


def decode(data: bytes) -> Frame:
    """The connection out of its JSON."""
    return parse(Connection, data)
