"""What the server sends back on a write, on the one channel the proxy
opens: the `content`."""

from typing import TYPE_CHECKING

from diverge_sdk._lazy import submodules

if TYPE_CHECKING:
    from . import (
        content as content,
    )

if not TYPE_CHECKING:
    __getattr__, __dir__ = submodules(__name__, ("content",))
