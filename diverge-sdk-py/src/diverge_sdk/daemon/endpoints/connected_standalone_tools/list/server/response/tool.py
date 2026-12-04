"""One connected tool, as the daemon holds it."""

from __future__ import annotations

from typing import Annotated

from pydantic import Field

from diverge_sdk._model import Model, is_empty, is_none
from diverge_sdk.daemon import key as daemon_key
from diverge_sdk.daemon._time import UtcDateTime
from diverge_sdk.daemon.creator import Creator
from diverge_sdk.daemon.endpoints.daemons.id import DaemonId
from diverge_sdk.daemon.reference.remote_tool import RemoteTool

from .key import Key

__all__ = ["ConnectedStandaloneTool", "key"]


class ConnectedStandaloneTool(Model):
    """One connected tool of the caller's: what the daemon knows of it.

    Everything here the daemon holds for the tool's life, so a list costs
    no more than the tools it names. What the tool is made from (its
    image, its limits, its mounts, its mode, the grants its container
    declares) is the other daemon's, and unknown here."""

    name: str | None = Field(default=None, exclude_if=is_none)
    """The name, as its create gave it, if it gave one; absent for a tool
    made with none, which is reached by its daemon, its tool there and its
    index alone."""
    daemon: DaemonId
    """The daemon the tool is on, by the ID of this daemon's record of it,
    as the create named it: the first of the route's daemons, where it has
    a route."""
    route: list[DaemonId] = Field(default_factory=list[DaemonId], exclude_if=is_empty)
    """The remote-daemon records the tool's connect is relayed through
    beyond `daemon`, as the create named them. Absent when empty: the tool
    is on `daemon`."""
    tool: RemoteTool
    """The tool on that daemon, by its template and its index there, as
    the create named it: see `reference.RemoteTool`."""
    index: Annotated[int, Field(ge=0, le=0xFFFF_FFFF_FFFF_FFFF)]
    """Its number among all connected tools of the caller's ever held from
    that daemon's tool, deleted ones included: the first is `1`, each
    after is one more, and no number is given twice. The daemon, the tool
    and the index together name the connected tool once and for all."""
    creator: Creator
    """Who made it: the client, over an endpoint, or the agent or the tool
    of the client's that did so through the daemon. One `Creator`, the
    direct maker."""
    created: UtcDateTime
    """When the create made it."""
    active: bool
    """Whether the tool is active now: a call or a read the daemon routed
    into it in flight, what its log marks `active`. Whether its connect is
    held is `deployed`."""
    last_active: UtcDateTime | None = Field(default=None, exclude_if=is_none)
    """When that last changed: the time its first call or read in flight
    began, if one is; the time its last ended, if not; absent for a tool
    never asked."""
    deployed: bool
    """Whether it is deployed now: the daemon holds the other daemon's
    connect on it."""
    last_deployed: UtcDateTime | None = Field(default=None, exclude_if=is_none)
    """When that last changed: the time the connect opened, if it is held;
    the time it was last let go, if not; absent for one never deployed."""
    attached_agent_instances: list[daemon_key.Agent] = Field(default_factory=list[daemon_key.Agent], exclude_if=is_empty)
    """The agents it is attached to directly, by `attach_agent_instance`,
    each by its `daemon.key`, in the order they were attached; absent for
    none."""
    attached_agent_templates: list[str] = Field(default_factory=list[str], exclude_if=is_empty)
    """The agent templates it is attached to, by `attach_agent_template`,
    each by its id, in the order they were attached; absent for none."""
    tags: list[str] = Field(default_factory=list[str], exclude_if=is_empty)
    """Its tags, sorted bytewise: what `tag` put on it and `untag` has not
    taken off. Absent when empty."""


def key(tool: ConnectedStandaloneTool) -> Key:
    """Keyed by the daemon, the tool there and the index, which together
    name the connected tool once and for all: see `Key`. The name is not
    in it, nor the route, which the three fix."""
    return Key(daemon=tool.daemon, tool=tool.tool, index=tool.index)
