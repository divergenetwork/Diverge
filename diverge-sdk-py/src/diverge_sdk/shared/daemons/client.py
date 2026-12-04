"""One message of a relayed daemon connection, held."""

from __future__ import annotations

__all__ = ["Owned", "of", "encode", "decode"]


class Owned:
    """One message the connector sent, held whole and unread: its bytes as the
    client half wrote them to its connection. The first of a connection
    are the handshake's frames, in the clear; every one after is a
    frame sealed under the connection's keys, which nothing between the
    two daemons can read. A relay forwards them as they are, and this
    type says nothing of what they hold."""

    __slots__ = ("_bytes",)

    def __init__(self, data: bytes) -> None:
        self._bytes = bytes(data)

    @staticmethod
    def of(data: bytes) -> Owned:
        """The message `data` are, copied."""
        return Owned(data)

    def bytes(self) -> bytes:
        """The message's bytes, for a wire."""
        return self._bytes

    def __eq__(self, other: object) -> bool:
        return isinstance(other, Owned) and other._bytes == self._bytes

    def __hash__(self) -> int:
        return hash(self._bytes)

    def __repr__(self) -> str:
        return f"Owned({self._bytes!r})"


def of(data: bytes) -> Owned:
    """The message `data` are, copied."""
    return Owned(data)


def encode(owned: Owned) -> bytes:
    """The message's bytes, as they are."""
    return owned.bytes()


def decode(data: bytes) -> Owned:
    """The message, as its bytes are."""
    return Owned(data)
