"""An entry of a mounted directory, renamed: the mount, where it is
and where it goes, answered with one message (ok, or error) then the
close.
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
