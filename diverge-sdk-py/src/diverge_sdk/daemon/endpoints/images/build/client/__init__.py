"""The client side of an image build: what a client sends.

`request` opens the scope, and `channel_request` is the one channel a
client opens on it: its cancel. A client asks and then listens; it has
nothing else to send, so there is no `response` here the way there is
on the other side.

# And a way to use it

`execute` performs the exchange rather than describing it: hand it a
`Handle` and the request, and read the build's output and its result
off the stream it hands back."""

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
