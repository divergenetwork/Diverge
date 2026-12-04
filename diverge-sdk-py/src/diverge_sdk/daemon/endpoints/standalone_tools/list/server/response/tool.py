"""One tool, as the daemon holds it."""

from __future__ import annotations

from typing import Annotated

from pydantic import Field

from diverge_sdk._model import Model, is_empty, is_none
from diverge_sdk.daemon import key as daemon_key
from diverge_sdk.daemon._time import UtcDateTime
from diverge_sdk.daemon.agent_log import Provider
from diverge_sdk.daemon.creator import Creator
from diverge_sdk.daemon.expose.exposure import Exposure
from diverge_sdk.shared.containers.info.mode import Mode
from diverge_sdk.shared.permission.grant import Grant

__all__ = ["Tool", "key"]


class Tool(Model):
    """One tool of the caller's: what the daemon knows of it.

    Everything here the daemon holds for the tool's life, so a list costs
    no more than the tools it names. What a tool was made from is its
    template's, named by id, and the mounts it added are its create's and
    its edits', and neither is repeated here. A connected tool is no tool
    of this family: it is listed by the `connected_standalone_tools` list.
    Nor is a dependency tool, listed under its template by the
    `dependency_tools` list."""

    name: str | None = Field(default=None, exclude_if=is_none)
    """The name, as its create gave it, if it gave one; absent for a tool
    made with none, which is reached by its template and its index
    alone."""
    template: str
    """The template it was made from, by id: the hash a
    `templates.create` answered."""
    index: Annotated[int, Field(ge=0, le=0xFFFF_FFFF_FFFF_FFFF)]
    """Its number among all tools of the caller's ever made from that
    template, deleted ones included: the first made is `1`, each after is
    one more, and no number is given twice. The template and the index
    together name the tool once and for all."""
    mode: Mode
    """How the tool is kept running, as its image's `mode` says: lazy, run
    while used, or eager, kept while any agent is attached or any connect
    is open. See `Mode`."""
    provider: Provider | None = Field(default=None, exclude_if=is_none)
    """The provider the container runs on, if it runs, or last ran on;
    absent for a tool that has never run. See `Provider`."""
    id: str | None = Field(default=None, exclude_if=is_none)
    """The container's id while it runs, as the provider's run answered
    it. Absent while the container does not run."""
    creator: Creator
    """Who made it: the client, over an endpoint, or the agent or the tool
    of the client's that did so through the daemon. One `Creator`, the
    direct maker."""
    created: UtcDateTime
    """When the create made it."""
    active: bool
    """Whether the tool is active now: working, a call or a read the
    daemon routed into it in flight, what its log marks `active`. Whether
    its container is up is `deployed`."""
    last_active: UtcDateTime | None = Field(default=None, exclude_if=is_none)
    """When that last changed: the time its first call or read in flight
    began, if one is; the time its last ended, if not; absent for a tool
    never asked."""
    deployed: bool
    """Whether its container is up now."""
    last_deployed: UtcDateTime | None = Field(default=None, exclude_if=is_none)
    """When that last changed: the time it came up, if it is up; the time
    it last went down, if not; absent for one never deployed."""
    attached_agent_instances: list[daemon_key.Agent] = Field(default_factory=list[daemon_key.Agent], exclude_if=is_empty)
    """The agents it is attached to directly, by `attach_agent_instance`,
    each by its `daemon.key` (its template and its index, with its name
    beside when it has one), in the order they were attached; absent for
    none."""
    attached_agent_templates: list[str] = Field(default_factory=list[str], exclude_if=is_empty)
    """The agent templates it is attached to, by `attach_agent_template`,
    each by its id, in the order they were attached; absent for none.
    Every agent of each has the tool."""
    permissions: list[Grant] = Field(default_factory=list[Grant], exclude_if=is_empty)
    """What its container declared it may ask of the daemon, at its
    registration when it last started: see `Grant`. Declared anew at every
    start. Absent when empty."""
    tags: list[str] = Field(default_factory=list[str], exclude_if=is_empty)
    """Its tags, sorted bytewise: what `tag` put on it and `untag` has not
    taken off. Absent when empty."""
    exposures: list[Exposure] = Field(default_factory=list[Exposure], exclude_if=is_empty)
    """What of it is reached at a public URL, as each came to: its
    template's exposures, in order, and then its own. See `Exposure`.
    Absent when empty."""


def key(tool: Tool) -> tuple[str, int]:
    """Keyed by the template and the index, which together name the tool
    once and for all; the name is not in it."""
    return (tool.template, tool.index)
