"""The server side of an exec: what the proxy sends.

`response` is the whole of it: the command's stream. The cancel is not
answered on its own channel: the scope's finish answers it."""

from typing import TYPE_CHECKING

from diverge_sdk._lazy import submodules

if TYPE_CHECKING:
    from . import (
        response as response,
    )

if not TYPE_CHECKING:
    __getattr__, __dir__ = submodules(__name__, ("response",))
