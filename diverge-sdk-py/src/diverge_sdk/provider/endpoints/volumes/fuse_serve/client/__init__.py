"""The client side of a volume FUSE serve: the request, the asks and the
cancel, and `execute`."""

from typing import TYPE_CHECKING

from diverge_sdk._lazy import submodules

from .execute import *  # noqa: F403

if TYPE_CHECKING:
    from . import (
        request as request,
        channel_request as channel_request,
    )

if not TYPE_CHECKING:
    __getattr__, __dir__ = submodules(__name__, ("request", "channel_request"))
