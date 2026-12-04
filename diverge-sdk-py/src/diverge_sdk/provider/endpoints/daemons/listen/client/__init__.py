"""The client side of a listen: the request, which carries nothing; the
cancel; and `execute`."""

from typing import TYPE_CHECKING

from diverge_sdk._lazy import submodules

if TYPE_CHECKING:
    from . import (
        request as request,
        channel_request as channel_request,
        execute as execute,
    )

if not TYPE_CHECKING:
    __getattr__, __dir__ = submodules(__name__, ("request", "channel_request", "execute"))
