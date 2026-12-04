"""The server side of an agent container begin: what the proxy sends.

`channel_request` is what it opens channels to ask the server for.
`channel_response` answers the channels the server opens into the
container. `response` is what comes back on channel `0`."""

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
