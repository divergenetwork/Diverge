"""The client side of a write: what the server sends.

`request` opens it: the destination, once. `channel_response` answers
the one channel the proxy opens: the content.

`channel_request` is the one channel the server opens on it: its
cancel. The server asks nothing else of a write it started; the content
is an answer, not an ask.

# And a way to use it

`execute` performs the exchange rather than describing it: hand it the
`Handle` to the proxy, the path and the content, and get back whether
the file landed."""

from typing import TYPE_CHECKING

from diverge_sdk._lazy import submodules

if TYPE_CHECKING:
    from . import (
        channel_request as channel_request,
        channel_response as channel_response,
        execute as execute,
        request as request,
    )

if not TYPE_CHECKING:
    __getattr__, __dir__ = submodules(__name__, ("channel_request", "channel_response", "execute", "request"))
