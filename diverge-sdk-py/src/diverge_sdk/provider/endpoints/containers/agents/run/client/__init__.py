"""The client side of an agent container run: what a client sends.

`request` opens the scope. `channel_request` reaches into the container
once it runs. `channel_response` answers the channels the provider
opens."""

from typing import TYPE_CHECKING

from diverge_sdk._lazy import submodules

if TYPE_CHECKING:
    from . import (
        channel_request as channel_request,
        channel_response as channel_response,
        request as request,
    )

__getattr__, __dir__ = submodules(__name__, ("channel_request", "channel_response", "request"))
