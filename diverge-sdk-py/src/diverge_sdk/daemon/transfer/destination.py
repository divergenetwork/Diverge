"""The four places a transfer lands."""

from __future__ import annotations

from typing import Annotated

from pydantic import Field, TypeAdapter

from diverge_sdk._model import Strict
from diverge_sdk.daemon import reference

__all__ = [
    "Destination",
    "DESTINATION",
    "AgentDestination",
    "ToolDestination",
    "DependencyDestination",
    "VolumeDestination",
]


class AgentDestination(Strict):
    """A path in an agent's container. The Rust's
    `Destination::Agent`."""

    agent: reference.Agent
    """The agent: see `reference.Agent`."""
    path: list[str]
    """The destination, as components from the container's root; at
    least one, each a name."""


class ToolDestination(Strict):
    """A path in a tool's container. The Rust's `Destination::Tool`."""

    tool: reference.Tool
    """The tool: see `reference.Tool`."""
    path: list[str]
    """The destination, as components from the container's root; at
    least one, each a name."""


class DependencyDestination(Strict):
    """A path in a dependency tool's container, while it runs. The
    Rust's `Destination::Dependency`."""

    dependency: reference.Dependency
    """The dependency tool: see `reference.Dependency`."""
    path: list[str]
    """The destination, as components from the container's root; at
    least one, each a name."""


class VolumeDestination(Strict):
    """A path in a volume. The Rust's `Destination::Volume`."""

    volume: reference.Volume
    """The volume: see `reference.Volume`."""
    path: list[str]
    """The destination, as components from the volume's root; at least
    one, each a name."""


Destination = Annotated[
    AgentDestination | ToolDestination | DependencyDestination | VolumeDestination,
    Field(union_mode="left_to_right"),
]
"""Where a transfer puts what it copies. Untagged JSON, told apart by
its members (`{"agent":...,"path":...}`, `{"tool":...,"path":...}`,
`{"dependency":...,"path":...}`, `{"volume":...,"path":...}`), and an
object with members of more than one does not validate.

A file source lands at `path`, replaced whole. A directory source lands
as `path`: each file of it at `path` joined with the file's path within
the source, every parent made, and nothing already at the destination
removed. A volume is written at rest: one a running container has, or
another download, upload or transfer is on, is the transfer's `held`. A
dependency tool is written only while it runs: one that does not is the
transfer's `no_destination`, and nothing is started for it."""

DESTINATION: TypeAdapter[AgentDestination | ToolDestination | DependencyDestination | VolumeDestination] = TypeAdapter(
    Destination
)
