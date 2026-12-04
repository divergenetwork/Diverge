"""Hearing what a server says on its own account.

A `request.Request` opens the channel and carries nothing, and
`response.Frame`s arrive on it for as long as it lives.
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
