"""The server side of a write: what the proxy sends.

`response` is what comes back on channel `0`: that the file landed, or
why not. `channel_request` is the one channel the proxy opens, for the
content.

There is no `channel_response`, because the server opens no channel on
a write for the proxy to answer."""

from typing import TYPE_CHECKING

from diverge_sdk._lazy import submodules

if TYPE_CHECKING:
    from . import (
        channel_request as channel_request,
        response as response,
    )

if not TYPE_CHECKING:
    __getattr__, __dir__ = submodules(__name__, ("channel_request", "response"))
