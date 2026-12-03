"""One connected tool of the caller's, named either of two ways."""

from __future__ import annotations

from typing import Annotated

from pydantic import Field, TypeAdapter

from diverge_sdk._model import Strict
from diverge_sdk.daemon.endpoints.daemons.id import DaemonId

from .remote_tool import RemoteTool

__all__ = [
    "ConnectedStandaloneTool",
    "CONNECTED_STANDALONE_TOOL",
    "ConnectedStandaloneToolName",
    "ConnectedStandaloneToolDaemonToolIndex",
]


class ConnectedStandaloneToolName(Strict):
    """By name: `{"name":...}`. The Rust's
    `ConnectedStandaloneTool::Name`."""

    name: str
    """The tool's name, as its create gave it. A tool given none is not
    reached this way."""


class ConnectedStandaloneToolDaemonToolIndex(Strict):
    """By what it is held from, and its index:
    `{"daemon":...,"tool":...,"index":...}`. The three name it once and
    for all, as its list item carries them. The Rust's
    `ConnectedStandaloneTool::DaemonToolIndex`."""

    daemon: DaemonId
    """The daemon the tool is on, by the ID of this daemon's record of
    it, as the create named it: see `daemons`."""
    tool: RemoteTool
    """The tool on that daemon, by its template and its index there, as
    the create named it: see `RemoteTool`."""
    index: Annotated[int, Field(ge=0, le=0xFFFF_FFFF_FFFF_FFFF)]
    """The tool's number among all connected tools of the caller's ever
    held from that daemon's tool, as its list item carries it."""


ConnectedStandaloneTool = Annotated[
    ConnectedStandaloneToolName | ConnectedStandaloneToolDaemonToolIndex,
    Field(union_mode="left_to_right"),
]
"""One connected tool of the caller's (another daemon's standalone tool,
held here by a `connected_standalone_tools.create`): by its name, or by
the daemon it is on, the tool as that daemon names it, and its index.
Untagged JSON, one object either way; an object with members of both
variants does not validate. A created standalone tool is none of these:
see `Tool`."""

CONNECTED_STANDALONE_TOOL: TypeAdapter[ConnectedStandaloneToolName | ConnectedStandaloneToolDaemonToolIndex] = TypeAdapter(
    ConnectedStandaloneTool
)
