"""Filetree response data.

A filetree response is a STREAM: one `Snapshot` carrying the whole
tree, then one delta per change (inserted, modified, or removed) for
as long as the caller watches. The rules governing that sequence are
ordering properties over a stream, which no schema can express; they
belong to the specification. What this module defines is the
vocabulary (a node, a frame) in the tagged JSON form a consumer reads,
with the postcard codec each rides the wire in, and `Root`, the tree a
consumer keeps.
"""

from typing import TYPE_CHECKING

from diverge_sdk._lazy import submodules

from .node import *  # noqa: F403
from .frame import *  # noqa: F403
from .root import *  # noqa: F403

if TYPE_CHECKING:
    from . import (
        json as json,
    )

if not TYPE_CHECKING:
    __getattr__, __dir__ = submodules(__name__, ('json', ))
