"""The daemon protocol: its exchange shapes and its endpoints."""

from typing import TYPE_CHECKING

from diverge_sdk._lazy import submodules

if TYPE_CHECKING:
    from . import (
        client as client,
        endpoints as endpoints,
    )

__getattr__, __dir__ = submodules(__name__, ('client', 'endpoints', ))
