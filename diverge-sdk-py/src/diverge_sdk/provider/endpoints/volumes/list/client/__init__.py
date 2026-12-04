"""The client side of a volume listing: the request, which carries
nothing; the cancel, the one channel a client opens on the scope; and
`execute`, which performs the exchange."""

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
