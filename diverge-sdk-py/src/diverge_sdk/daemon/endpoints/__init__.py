"""Every request a daemon serves, one package each, under its family."""

from typing import TYPE_CHECKING

from diverge_sdk._lazy import submodules

if TYPE_CHECKING:
    from . import (
        daemons as daemons,
        info as info,
    )

__getattr__, __dir__ = submodules(__name__, ('daemons', 'info', ))
