"""The client side of a tree: what the server sends.

`request` opens it: the paths to leave out, once. `channel_request`
closes it, and is the only other thing the server ever sends on it:
everything in between travels the other way.

# And a way to use it

`execute` performs the exchange rather than describing it: hand it the
`Handle` to the proxy and what to leave out, and get back the tree as a
stream and the handle that cancels it."""

from typing import TYPE_CHECKING

from diverge_sdk._lazy import submodules

if TYPE_CHECKING:
    from . import (
        channel_request as channel_request,
        execute as execute,
        request as request,
    )

if not TYPE_CHECKING:
    __getattr__, __dir__ = submodules(__name__, ("channel_request", "execute", "request"))
