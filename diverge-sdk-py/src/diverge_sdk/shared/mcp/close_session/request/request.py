"""Asking for a session to be closed."""

from __future__ import annotations

__all__ = ["Request", "encode", "decode"]

Request = None
"""Close the session: `None`, carrying nothing. The session it closes
is the one its `session.Sessioned` envelope names, and there is nothing
else to say about closing it. It is a type all the same, for the reason
the notifications request gives."""


def encode(request: None = None) -> bytes:
    """Nothing at all. Which channel it arrives on says what it is."""
    del request
    return b""


def decode(data: bytes) -> None:
    """Nothing: whatever bytes are there are ignored rather than
    rejected, as the notifications request ignores them."""
    del data
