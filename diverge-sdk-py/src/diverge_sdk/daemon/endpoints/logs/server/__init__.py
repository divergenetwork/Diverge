"""The server side of a logs read: what the daemon sends.

`response` is the whole of it. The daemon answers with what matches,
and watching goes on answering; it opens no channels of its own, so
there is no `request` here."""

from typing import TYPE_CHECKING

from diverge_sdk._lazy import submodules

if TYPE_CHECKING:
    from . import (
        response as response,
    )

__getattr__, __dir__ = submodules(__name__, ("response",))
