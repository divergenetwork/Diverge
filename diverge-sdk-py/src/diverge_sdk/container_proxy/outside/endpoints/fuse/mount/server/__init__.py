"""The server side of a mount: what the proxy sends.

`response` is what comes back on channel `0`: that the mount is made,
or why not. `channel_request` is the mount's asks, each on a channel of
its own.

There is no `channel_response`, because the server opens no channel on
a mount for the proxy to answer."""

from typing import TYPE_CHECKING

from diverge_sdk._lazy import submodules

if TYPE_CHECKING:
    from . import (
        channel_request as channel_request,
        response as response,
    )

if not TYPE_CHECKING:
    __getattr__, __dir__ = submodules(__name__, ("channel_request", "response"))
