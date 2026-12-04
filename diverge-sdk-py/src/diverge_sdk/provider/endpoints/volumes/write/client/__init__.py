"""The client side of a volume write: the request, the cancel, the
content frames (`channel_response`), and `execute`."""

from typing import TYPE_CHECKING

from diverge_sdk._lazy import submodules

from .execute import *  # noqa: F403

if TYPE_CHECKING:
    from . import (
        request as request,
        channel_request as channel_request,
        channel_response as channel_response,
    )

if not TYPE_CHECKING:
    __getattr__, __dir__ = submodules(__name__, ("request", "channel_request", "channel_response"))
