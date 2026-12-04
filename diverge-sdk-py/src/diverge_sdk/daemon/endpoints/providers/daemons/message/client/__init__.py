"""The client side of a message: what a client sends.

`request` opens the scope, and `channel_request` is the one channel a
client opens on it, the cancel. `execute` performs the exchange: hand
it a `Handle` and the request, and wait on, or cancel, the `Pending`
it hands back."""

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
