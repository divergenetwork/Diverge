"""Asking to hear what a server says."""

from __future__ import annotations

__all__ = ["Request", "encode", "decode"]

Request = None
"""Open the notification stream: `None`, carrying nothing.

MCP is the reason rather than an economy: every other exchange here is
a JSON-RPC method, and a request naming one carries its params. This is
not a method: in Streamable HTTP a client opens the notification
stream with a bare `GET` on the same url it POSTs everything else to.
So the empty payload is the request, whole. It is a type all the same,
so that a frame naming five exchanges names them the same way."""


def encode(request: None = None) -> bytes:
    """Nothing at all. Which channel it arrives on says what it is."""
    del request
    return b""


def decode(data: bytes) -> None:
    """Nothing: whatever bytes are there are ignored rather than
    rejected. A reader that found something has met a writer from a
    version that gave it one, and the channel already said what was
    meant."""
    del data
