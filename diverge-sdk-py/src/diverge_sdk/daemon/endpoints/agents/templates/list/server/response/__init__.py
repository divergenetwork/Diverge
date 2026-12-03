"""The list response: a template added, changed or removed, the word that
the list is whole, forbidden, or a failure. `Listed` is what one is: its
id, when it was made, who made it, its tags, the tools attached to it,
and the template (`Shown`, its arguments where asked for)."""

from diverge_sdk._lazy import submodules

from .frame import *  # noqa: F403
from .listed import *  # noqa: F403

__getattr__, __dir__ = submodules(__name__, ())
