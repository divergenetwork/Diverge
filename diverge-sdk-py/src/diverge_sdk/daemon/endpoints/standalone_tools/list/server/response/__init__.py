"""The list response: a tool added, changed or removed, the word that the
list is whole, forbidden, or a failure. `Tool` is what one is: one tool
as the daemon holds it (its name, the template it was made from and its
index, who made it, whether its container runs and where, the agents it
is attached to, and its tags)."""

from diverge_sdk._lazy import submodules

from .frame import *  # noqa: F403
from .tool import *  # noqa: F403

__getattr__, __dir__ = submodules(__name__, ())
