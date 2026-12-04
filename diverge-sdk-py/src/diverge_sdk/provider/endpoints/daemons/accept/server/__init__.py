"""The provider's side of an accept: the one response, the channels it
opens (one per connection announced), and what the daemon's halves
carry back."""

from typing import TYPE_CHECKING

from diverge_sdk._lazy import submodules

if TYPE_CHECKING:
    from . import (
        channel_request as channel_request,
        channel_response as channel_response,
        response as response,
    )

if not TYPE_CHECKING:
    __getattr__, __dir__ = submodules(__name__, ("channel_request", "channel_response", "response"))
