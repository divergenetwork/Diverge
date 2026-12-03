"""The connected tool as a patch sees it."""

from __future__ import annotations

from diverge_sdk._model import Strict

__all__ = ["Editable"]


class Editable(Strict):
    """The members of a connected tool an edit may change, as one JSON
    document: what a patch is applied to, and what its result must be
    again: every member present, a member the patch takes away read as
    absent, and no member this type does not have. Its name and nothing
    else: the daemon, the route and the tool it is held from are fixed at
    its create, and what it is made from is the other daemon's."""

    name: str | None = None
    """The name, unique across the daemon's standalone and connected tools
    together; another's is the edit's `in_use`. `None`, the tool has no
    name, and is reached once and for all only."""
