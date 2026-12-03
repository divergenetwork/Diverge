"""The list response: a connected tool added, changed or removed, the
word that the list is whole, forbidden, or a failure.
`ConnectedStandaloneTool` is what one is: one connected tool as the
daemon holds it (its name, its daemon, its route, the tool there, its
index, who made it, whether it is active and deployed, the agents and
templates it is attached to, and its tags); `Key` is what tells one from
another."""

from diverge_sdk._lazy import submodules

from .frame import *  # noqa: F403
from .key import *  # noqa: F403
from .tool import *  # noqa: F403

__getattr__, __dir__ = submodules(__name__, ())
