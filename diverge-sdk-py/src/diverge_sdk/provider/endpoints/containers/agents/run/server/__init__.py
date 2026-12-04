"""The server side of an agent container run: what a provider sends.

`channel_request` is what it opens channels to ask the caller for.
`channel_response` answers the channels the caller opens into the
container. `response` is what comes back on channel `0`. And the
provider's own `handle` answers the request: the scope served whole,
from the request to the finish."""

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
