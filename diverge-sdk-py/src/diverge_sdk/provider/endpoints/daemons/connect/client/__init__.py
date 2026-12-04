"""The connector's side of a connect: the request naming the acceptor,
the cancel, what it answers on the provider's channel (its client
frames), and `execute`, which performs the exchange."""

from typing import TYPE_CHECKING

from diverge_sdk._lazy import submodules

if TYPE_CHECKING:
    from . import (
        request as request,
        channel_request as channel_request,
        channel_response as channel_response,
        execute as execute,
    )

if not TYPE_CHECKING:
    __getattr__, __dir__ = submodules(__name__, ("request", "channel_request", "channel_response", "execute"))
