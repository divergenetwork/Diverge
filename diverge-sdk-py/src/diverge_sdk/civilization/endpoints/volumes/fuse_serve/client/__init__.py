"""The client side of a volume FUSE serve: what a client sends.

`request` opens the scope, and `channel_request` is what a client
opens on it once it is served: the asks, the file tree and the cancel.

# And a way to use it

`execute` performs the exchange rather than describing it: hand it a
`Handle` and the request, and get the served scope, held."""

from typing import TYPE_CHECKING

from diverge_sdk._lazy import submodules

from .execute import *  # noqa: F403

if TYPE_CHECKING:
    from . import (
        channel_request as channel_request,
        request as request,
    )

if not TYPE_CHECKING:
    __getattr__, __dir__ = submodules(__name__, ("channel_request", "request",))
