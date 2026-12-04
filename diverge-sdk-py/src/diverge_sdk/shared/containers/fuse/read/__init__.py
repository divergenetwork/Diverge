"""A piece of a mounted file, read: the mount, the path, an offset
and a length, answered with one message (the bytes there, or that
there is no file) then the close.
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
