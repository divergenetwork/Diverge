"""A connection past its handshake."""

from __future__ import annotations

from dataclasses import dataclass

from ..connection import Connection
from .peer import Peer

__all__ = ["Handshook"]


@dataclass(frozen=True, slots=True)
class Handshook:
    """The connection, handed back once its handshake is done (sealed, so
    every frame from here on crosses the transport encrypted) and the
    other end it is with."""

    connection: Connection
    """The connection, ready for a router or a session."""
    peer: Peer
    """The other end, verified, and proven to hold the key its token
    names."""
