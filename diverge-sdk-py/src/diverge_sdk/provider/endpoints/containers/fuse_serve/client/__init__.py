"""The client side of a container FUSE serve: what a client sends.

`request` opens the scope: the container and the subtree, once.
`channel_request` is what the client opens on it: the nine asks, the
cancel that ends the scope, and the tree.

# And a way to use it

`execute` performs the exchange rather than describing it: hand it a
`Handle` and a `request.Frame`, get an `execute.ExecuteHandle` that asks
one ask at a time, opens the tree, and cancels."""

from typing import TYPE_CHECKING

from diverge_sdk._lazy import submodules

if TYPE_CHECKING:
    from . import (
        channel_request as channel_request,
        execute as execute,
        request as request,
    )

if not TYPE_CHECKING:
    __getattr__, __dir__ = submodules(__name__, ("channel_request", "request", "execute"))
