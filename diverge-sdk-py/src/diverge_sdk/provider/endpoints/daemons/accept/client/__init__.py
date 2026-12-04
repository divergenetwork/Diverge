"""The daemon's side of an accept: the request (the tag alone), the
channels it opens (its half of a connection, and the cancel), what it
answers on the provider's halves, and `execute`, which performs the
exchange."""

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
