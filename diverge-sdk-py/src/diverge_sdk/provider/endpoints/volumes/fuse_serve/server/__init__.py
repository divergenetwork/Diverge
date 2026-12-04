"""The server side of a volume FUSE serve: the answer, and the answers to
each ask (`channel_response`)."""

from typing import TYPE_CHECKING

from diverge_sdk._lazy import submodules

if TYPE_CHECKING:
    from . import (
        response as response,
        channel_response as channel_response,
    )

if not TYPE_CHECKING:
    __getattr__, __dir__ = submodules(__name__, ("response", "channel_response"))
