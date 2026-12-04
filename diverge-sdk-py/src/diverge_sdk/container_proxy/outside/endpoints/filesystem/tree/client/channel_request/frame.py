"""What a client's channel request frame carries for a tree."""

from __future__ import annotations

from typing import TypeAlias

from diverge_sdk.wire import cancel as wire_cancel

__all__ = ["Frame", "CANCELS", "encode", "decode"]

Frame: TypeAlias = None
"""Cancel the watch: the only thing the server asks of a running tree,
and the whole of what this channel carries. A payload is nothing at
all: which scope it arrived on says which tree.

A tree has one and a read does not because a tree is a scope that does
not end by itself: without this the only way to be done with one is to
stop reading, which tells the proxy nothing, and leaves it watching a
tree nobody is listening about.

Its answer is a bare finish. It is the scope's cancel, as `wire.cancel`
states one: it needs no room, and is acted on where it arrives. This
channel is answered with a bare finish, and then comes the end of the
SCOPE, after which nothing bearing this scope follows on any channel;
so the server sees its tree end the way a tree always ends: the stream
stops, with a finish rather than a silence. Closing the connection ends
the container; this ends one subscription and nothing else. And it
touches nothing: looking away leaves everything where it was."""

CANCELS: wire_cancel.Cancels = wire_cancel.any()
"""What the request says of cancels: any channel request on its scope is
the scope's cancel, and its payload is nothing."""


def encode(frame: None = None) -> bytes:
    """Nothing at all."""
    del frame
    return b""


def decode(data: bytes) -> None:
    """Whatever bytes arrive are ignored: there are none to send, so a
    peer that sent some knows something this version does not, and
    leaving room for it is cheaper than refusing it."""
    del data
