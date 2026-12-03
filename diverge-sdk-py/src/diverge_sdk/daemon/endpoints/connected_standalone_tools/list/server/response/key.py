"""A connected tool as a key: what never changes of it."""

from __future__ import annotations

from dataclasses import dataclass

from diverge_sdk.daemon.endpoints.daemons.id import DaemonId
from diverge_sdk.daemon.reference.remote_tool import RemoteTool

__all__ = ["Key"]


@dataclass(frozen=True)
class Key:
    """A `ConnectedStandaloneTool` less every member that may change while
    it is listed, and less its name and its route: the daemon, the tool
    there and the index, which is what a listing tells one connected tool
    from another by, and what a `daemon.key.Tool`'s `connected_standalone`
    carries. Never on the wire as itself; compared by value."""

    daemon: DaemonId
    """The daemon record's ID."""
    tool: RemoteTool
    """The tool on that daemon, by its template and its index there."""
    index: int
    """The index among the connected tools held from that tool."""

    def __hash__(self) -> int:
        return hash((self.daemon, self.tool.template, self.tool.index, self.index))
