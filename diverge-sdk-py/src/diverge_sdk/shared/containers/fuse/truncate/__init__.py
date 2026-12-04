"""A mounted file, cut or extended to a length: the mount, the path
and the size, answered with one message (ok, or why not) then the
close. What a `truncate(2)`, an `O_TRUNC` open and a `ftruncate(2)`
become.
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
