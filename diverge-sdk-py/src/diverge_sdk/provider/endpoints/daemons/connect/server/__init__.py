"""The provider's side of a connect: the responses (the connection open,
then the acceptor's frames) and the one channel it opens for the
connector's frames."""

from typing import TYPE_CHECKING

from diverge_sdk._lazy import submodules

if TYPE_CHECKING:
    from . import (
        channel_request as channel_request,
        response as response,
    )

if not TYPE_CHECKING:
    __getattr__, __dir__ = submodules(__name__, ("channel_request", "response"))
