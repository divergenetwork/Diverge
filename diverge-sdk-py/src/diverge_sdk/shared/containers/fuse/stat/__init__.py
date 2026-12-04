"""A mounted entry, described: the mount and the path, answered with
one message (what it is, how long, whose, with what permissions, and
when it last changed, or that there is nothing there) then the close.
The ask a file's attributes or a path's existence costs, instead of the
bytes or the parent's listing.
"""

from typing import TYPE_CHECKING

from diverge_sdk._lazy import submodules

from .stat import *  # noqa: F403

if TYPE_CHECKING:
    from . import (
        request as request,
        response as response,
    )

if not TYPE_CHECKING:
    __getattr__, __dir__ = submodules(__name__, ('request', 'response', ))
