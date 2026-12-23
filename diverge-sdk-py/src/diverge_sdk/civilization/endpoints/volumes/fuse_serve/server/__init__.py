"""The server side of a volume FUSE serve: what the civilization sends.

`response` is the one answer on the main stream. `channel_response` is
what answers each channel a caller opens: the provider's serve's own
answers, as the provider gave them. The civilization opens no channel on the
scope."""

from typing import TYPE_CHECKING

from diverge_sdk._lazy import submodules

if TYPE_CHECKING:
    from . import (
        channel_response as channel_response,
        response as response,
    )

if not TYPE_CHECKING:
    __getattr__, __dir__ = submodules(__name__, ("channel_response", "response",))
