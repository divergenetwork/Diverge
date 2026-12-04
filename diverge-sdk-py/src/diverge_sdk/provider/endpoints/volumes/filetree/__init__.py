"""Seeing what a volume holds: one snapshot of its tree.

A caller names a volume and a subtree of it, empty for the whole; a
provider answers with the tree as it is, once, and finishes. A
snapshot, not a watch: every directory in it has `changes` `false`,
and a caller that wants to know what changed asks again. It takes the
volume to itself, so nothing moves underneath the walk. Split by who
SENDS: the ask and the cancel are in `client`, the answer in
`server`."""

from typing import TYPE_CHECKING

from diverge_sdk._lazy import submodules

if TYPE_CHECKING:
    from . import (
        client as client,
        server as server,
    )

if not TYPE_CHECKING:
    __getattr__, __dir__ = submodules(__name__, ("client", "server"))
