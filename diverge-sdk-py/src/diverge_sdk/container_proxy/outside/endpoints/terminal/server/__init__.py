"""The server side of a terminal: what the proxy sends.

`response` is the whole of it: the terminal's output."""

from typing import TYPE_CHECKING

from diverge_sdk._lazy import submodules

if TYPE_CHECKING:
    from . import (
        response as response,
    )

__getattr__, __dir__ = submodules(__name__, ("response",))
