"""The list response: an agent added, changed or removed, the word that
the list is whole, forbidden, or a failure. `Agent` is what one is: one
agent as the daemon holds it (its name, its template and its number
among the agents made from it, who made it, its activity, its provider,
its log's length, the tools attached to it, and its tags)."""

from typing import TYPE_CHECKING

from diverge_sdk._lazy import submodules

from .agent import *  # noqa: F403
from .frame import *  # noqa: F403

__getattr__, __dir__ = submodules(__name__, ())
