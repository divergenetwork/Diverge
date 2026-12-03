"""What more than one endpoint is made of."""

from typing import TYPE_CHECKING

from diverge_sdk._lazy import submodules

if TYPE_CHECKING:
    from . import (
        error as error,
        relay as relay,
    )

__getattr__, __dir__ = submodules(__name__, ('error', 'relay', ))
