"""The client side of a frontend request: what the server sends.

`request` opens it with the request's head. `channel_request` is
everything the server puts in after: the body, its end, the cancel.
`execute` performs it: the answer as a stream, and the handle that
writes."""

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
