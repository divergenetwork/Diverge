"""Watching the container's tree.

The server names what to leave out and gets the tree, then keeps getting
the changes to it until it cancels. Split by who SENDS: the request and
the cancel go in `client`, the stream comes back in `server`.

The cancel is what makes this a scope with two things to send. A read
answers and finishes; a tree reports until somebody cancels, and the
server may open as many as it likes, each a subscription of its own
that starts whole.

The stream itself is `shared.filetree`'s, not a second description of
the same thing."""

from typing import TYPE_CHECKING

from diverge_sdk._lazy import submodules

if TYPE_CHECKING:
    from . import (
        client as client,
        server as server,
    )

if not TYPE_CHECKING:
    __getattr__, __dir__ = submodules(__name__, ("client", "server"))
