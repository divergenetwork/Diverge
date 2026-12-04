"""The client side of an exec: what the server sends.

`request` opens it: the command, once. `channel_request` cancels it,
killing the command, and is the only other thing the server ever sends
on it. `execute` performs the exchange: the output as a stream, and the
handle that cancels it."""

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
