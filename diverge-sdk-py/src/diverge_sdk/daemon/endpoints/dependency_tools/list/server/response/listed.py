"""One dependency tool, as the daemon holds it."""

from __future__ import annotations

from typing import Annotated

from pydantic import Field

from diverge_sdk._model import Model, is_empty, is_none
from diverge_sdk.daemon import key as daemon_key
from diverge_sdk.daemon._time import UtcDateTime
from diverge_sdk.daemon.creator import Creator
from diverge_sdk.daemon.expose.exposure import Exposure
from diverge_sdk.shared.containers.info.mode import Mode
from diverge_sdk.shared.containers.info.scope import Scope
from diverge_sdk.shared.permission.grant import Grant

from .attached import Attached
from .run import Run
from .shown import Shown

__all__ = ["Listed", "key"]


class Listed(Model):
    """One dependency tool of the caller's: its template and its owner,
    which together name it, when it was made, who made it, its tags, the
    template, with its arguments where the request asked for them, the
    agents that depend on it, and its run, if its container is up. The
    tags are the tool's and not the template's: not in it, and not in its
    hash."""

    id: str
    """The template, by id: the lowercase hexadecimal SHA-256 of its
    canonical bytes, as `dependency_tools` states it. An agent calls the
    tool's MCP tools by the id's first eight characters, as a prefix."""
    owner: daemon_key.Owner
    """Whose the tool is, as its image's scope decides: the one agent, or
    nobody. See `daemon.key.Owner`."""
    mode: Mode
    """How the tool is kept running, as its image's `mode` says: lazy, run
    while anything holds it, or eager, held as well by any agent attached
    to it. See `Mode`."""
    scope: Scope
    """How far the tool is shared, as its image's `scope` says: one per
    agent, or one for all. See `Scope`."""
    index: Annotated[int, Field(ge=0, le=0xFFFF_FFFF_FFFF_FFFF)]
    """Its number among all dependency tools ever made from the template,
    whatever their owners: the first is `1`, and no number is given twice.
    The template and the index name the tool once and for all, as an
    `events` party does."""
    created: UtcDateTime
    """When the first registration that declared the template under this
    owner made the tool. On the wire an RFC 3339 timestamp in UTC."""
    creator: Creator
    """Who made it: the agent whose registration first declared the
    template under this owner. One `Creator`, the direct maker."""
    tags: list[str] = Field(default_factory=list[str], exclude_if=is_empty)
    """Its tags, sorted bytewise: what `tag` put on it and `untag` has not
    taken off. Absent when empty."""
    template: Shown
    """The template: every member of it, as the program declared it, and
    its `arguments` only where the request said `"arguments": true`. See
    `Shown`. With the arguments it is the bytes the id is the hash of;
    without them it is not."""
    agents: list[Attached] = Field(default_factory=list[Attached], exclude_if=is_empty)
    """The agents that depend on it now: every agent whose LAST
    registration declared the template under this owner, in the order
    they first did, each with when it last did: see `Attached`. At most
    one for an instance tool. Absent when empty."""
    active: bool
    """Whether it is active now: working, a call or a read the daemon
    routed into it in flight, what its log marks `active`."""
    last_active: UtcDateTime | None = Field(default=None, exclude_if=is_none)
    """When that last changed: the time its first call or read in flight
    began, if one is; the time its last ended, if not; absent for a tool
    never asked."""
    deployed: bool
    """Whether its container is up now."""
    last_deployed: UtcDateTime | None = Field(default=None, exclude_if=is_none)
    """When that last changed: the time its container came up, if it is
    up; the time it last went down, if not; absent for one never
    deployed."""
    run: Run | None = Field(default=None, exclude_if=is_none)
    """Its run, while it is deployed: see `Run`. Absent while it does not
    run."""
    permissions: list[Grant] = Field(default_factory=list[Grant], exclude_if=is_empty)
    """What its container declared it may ask of the daemon, at its
    registration when it last started: see `Grant`. Declared anew at every
    start. Absent when empty."""
    exposures: list[Exposure] = Field(default_factory=list[Exposure], exclude_if=is_empty)
    """What of it is reached at a public URL, as each of its template's
    exposures came to. See `Exposure`. Absent when empty, and empty while
    no agent's latest registration declares the tool."""


def key(listed: Listed) -> tuple[str, daemon_key.Owner]:
    """Keyed by the template's id and the owner, which together name the
    dependency tool."""
    return (listed.id, listed.owner)
