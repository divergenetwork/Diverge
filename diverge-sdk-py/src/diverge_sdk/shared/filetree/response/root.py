"""The filetree's root, and the fold that keeps it current."""

from __future__ import annotations

from .frame import Inserted, Modified, Removed, Snapshot
from .node import Directory, File, Symlink

__all__ = ["Root"]

_Node = File | Directory | Symlink


class Root:
    """The filetree's root: the whole tree, as the root's entries.

    The root is deliberately NOT a node. A node is something the tree
    contains, addressable by a path and subject to deltas; the root is
    the thing doing the containing. It has no name, no metadata, and no
    path: every path is expressed relative to it.

    The root IS its entries: written as JSON as the bare list
    (`json()`). It is also the shape a consumer materializes: applying
    deltas means editing this list, so what a consumer holds and what a
    snapshot delivers are the same type."""

    __slots__ = ("children",)

    children: list[_Node]
    """The root's entries, recursively. An empty root is an empty list,
    never absent."""

    def __init__(self, children: list[_Node] | None = None) -> None:
        self.children = [] if children is None else children

    def update(self, frame: Snapshot | Inserted | Modified | Removed) -> None:
        """Fold one frame into this tree.

        This is THE fold. Every holder of a materialized tree applies
        frames the same way, so that two consumers fed the same stream
        cannot disagree about what it meant.

        **Lenient by design.** A frame that cannot be applied (an empty
        path, a parent that is missing or is not a directory) is
        DROPPED, never guessed at. The fold does not fabricate the
        directories a path implies: a tree that is missing a subtree is
        recoverable from the next snapshot, whereas a tree containing
        invented nodes is wrong in a way nothing detects.

        **Replay-safe.** `Inserted` and `Modified` both place a complete
        node, so applying either twice is a no-op, and applying one
        where the other was expected still lands the right value.
        `Removed` of a path already empty is nothing, and a `Snapshot`
        replaces the tree whole whenever it comes."""
        if isinstance(frame, Snapshot):
            self.children = frame.children
        elif isinstance(frame, (Inserted, Modified)):
            self._place(frame.path, frame.node)
        else:
            self._detach(frame.path)

    def json(self) -> list[_Node]:
        """The bare list, which is how a root is written."""
        return self.children

    def _place(self, path: list[str], node: _Node) -> None:
        if not path:
            return
        siblings = _descend(self.children, path[:-1])
        if siblings is None:
            return
        for at, child in enumerate(siblings):
            if child.name == path[-1]:
                siblings[at] = node
                return
        siblings.append(node)

    def _detach(self, path: list[str]) -> None:
        if not path:
            return
        siblings = _descend(self.children, path[:-1])
        if siblings is None:
            return
        for at, child in enumerate(siblings):
            if child.name == path[-1]:
                del siblings[at]
                return


def _descend(children: list[_Node], components: list[str]) -> list[_Node] | None:
    """Walk `components` down from `children`, following each into its
    directory's entries. `None` if a component is absent or names
    something that is not a directory."""
    here = children
    for component in components:
        found = next((child for child in here if child.name == component), None)
        if not isinstance(found, Directory):
            return None
        here = found.children
    return here
