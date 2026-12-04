"""A piece of a mounted file, written: the mount, the path, an offset
and the bytes, in place, answered with one message (ok, or why not)
then the close.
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
