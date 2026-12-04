"""A mounted entry's attributes, changed: the mount, the path, and
which of the mode, the owner, the group and the times to set, answered
with one message (ok, or why not) then the close. What a `chmod(2)`, a
`chown(2)` and a `utimensat(2)` become.
"""

from typing import TYPE_CHECKING

from diverge_sdk._lazy import submodules

from .attrs import *  # noqa: F403

if TYPE_CHECKING:
    from . import (
        request as request,
        response as response,
    )

if not TYPE_CHECKING:
    __getattr__, __dir__ = submodules(__name__, ('request', 'response', ))
