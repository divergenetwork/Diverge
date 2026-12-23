"""The client side of a tools connect: what a client sends. `request`
opens the scope, and `channel_request` is every channel a client may
open on it: the disconnect, the five MCP exchanges, and a hold.
`channel_response` is what the holder of a connect answers a message
the civilization sends over it. `execute` performs the exchange and hands
back a handle on the tool."""

from typing import TYPE_CHECKING

from diverge_sdk._lazy import submodules

from .execute import *  # noqa: F403

if TYPE_CHECKING:
    from . import (
        channel_request as channel_request,
        channel_response as channel_response,
        request as request,
    )

if not TYPE_CHECKING:
    __getattr__, __dir__ = submodules(__name__, ('channel_request', 'channel_response', 'request', ))
