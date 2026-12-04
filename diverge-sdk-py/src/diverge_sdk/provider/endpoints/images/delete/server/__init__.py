"""The server side of an image deletion: what the provider sends (`response`)."""

from typing import TYPE_CHECKING

from diverge_sdk._lazy import submodules

if TYPE_CHECKING:
    from . import (
        response as response,
    )

__getattr__, __dir__ = submodules(__name__, ("response",))
