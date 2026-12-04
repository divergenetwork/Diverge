"""The client side of a serve: what the server sends.

`request` opens it: the subtree, once. `channel_request` is what the
server opens on it: the nine asks, the cancel that ends the scope, and
the tree.

There is no `channel_response`. The proxy opens no channel on a serve:
it answers.

# And a way to use it

`execute` performs the exchange rather than describing it: hand it the
`Handle` to the proxy and the path, and get back an `ExecuteHandle` that
asks one ask at a time, relays one as it came, opens the tree, and
cancels the scope."""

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
