"""The server side of an expose run: the provider's answer
(`response`), its half of each forwarded request (`channel_request`),
and the body it answers the connector's half with
(`channel_response`)."""

from typing import TYPE_CHECKING

from diverge_sdk._lazy import submodules

if TYPE_CHECKING:
    from . import (
        channel_request as channel_request,
        channel_response as channel_response,
        response as response,
    )

if not TYPE_CHECKING:
    __getattr__, __dir__ = submodules(__name__, ("response", "channel_request", "channel_response"))
