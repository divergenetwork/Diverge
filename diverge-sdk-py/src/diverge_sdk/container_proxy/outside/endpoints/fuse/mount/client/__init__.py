"""The client side of a mount: what the server sends.

`request` opens the scope: a path and a kind, once.
`channel_response` answers the asks the proxy opens on it.

There is no `channel_request`. The server opens no channel on a mount;
it has everything it needs from the path.

# And a way to use it

`execute` performs the exchange rather than describing it: hand it the
`Handle` to the proxy, the path and the kind, and get back the mount's
handle and the asks it makes."""

from typing import TYPE_CHECKING

from diverge_sdk._lazy import submodules

if TYPE_CHECKING:
    from . import (
        channel_response as channel_response,
        execute as execute,
        request as request,
    )

if not TYPE_CHECKING:
    __getattr__, __dir__ = submodules(__name__, ("channel_response", "execute", "request"))
