"""The client side of an image push: the request, its cancel, the answers
to the provider's asks, and `execute` and `serve`."""

from typing import TYPE_CHECKING

from diverge_sdk._lazy import submodules

from .execute import *  # noqa: F403

if TYPE_CHECKING:
    from . import (
        channel_request as channel_request,
        channel_response as channel_response,
        request as request,
    )

if not TYPE_CHECKING:
    __getattr__, __dir__ = submodules(__name__, ("channel_request", "channel_response", "request"))
