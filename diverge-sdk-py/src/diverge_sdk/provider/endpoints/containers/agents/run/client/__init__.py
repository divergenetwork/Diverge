"""The client side of an agent container run: what a client sends.

`request` opens the scope. `channel_request` reaches into the container
once it runs. `channel_response` answers the channels the provider
opens. `execute` performs the exchange."""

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
    __getattr__, __dir__ = submodules(__name__, ("channel_request", "channel_response", "request", "execute"))
