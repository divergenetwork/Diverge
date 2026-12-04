"""Listing the resources a server offers.

A `request.Request` opens the channel and a `response.Frame` answers
it, once. A listing longer than one answer is several exchanges, each
carrying the cursor the last one ended with.
"""

from typing import TYPE_CHECKING

from diverge_sdk._lazy import submodules

if TYPE_CHECKING:
    from . import (
        request as request,
        response as response,
    )

if not TYPE_CHECKING:
    __getattr__, __dir__ = submodules(__name__, ('request', 'response', ))
