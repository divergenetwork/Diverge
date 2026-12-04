"""The client side of a read: what the server sends.

`request` asks (one file, once) and `channel_request` is the one channel
opened on the scope: its cancel.

There is no `channel_response`: a read is one question, and nothing is
asked back on it.

# And a way to use it

`execute` performs the exchange rather than describing it: hand it the
`Handle` to the proxy and the path, and get back the file's bytes as a
stream."""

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
