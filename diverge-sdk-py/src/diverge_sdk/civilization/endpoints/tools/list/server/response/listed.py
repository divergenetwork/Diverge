"""One tool, as the civilization holds it."""

from __future__ import annotations

from pydantic import Field

from diverge_sdk._model import Model, is_empty, is_none
from diverge_sdk.civilization import key as civilization_key
from diverge_sdk.civilization._time import UtcDateTime
from diverge_sdk.civilization.creator import Creator
from diverge_sdk.civilization.expose.exposure import Exposure
from diverge_sdk.shared.containers.info.mode import Mode
from diverge_sdk.shared.containers.info.scope import Scope
from diverge_sdk.shared.permission.grant import Grant

from diverge_sdk.civilization.endpoints.tools.templates.shown import Shown

from .attached import Attached
from .run import Run

__all__ = ["Listed", "key"]


class Listed(Model):
    """One tool: its template and its owner, which together name it, when
    it was made, who made it, its tags, the template, with its arguments
    where the request asked for them, the agents that have it, and its
    run, if its container is up. The tags are the tool's and not the
    template's: not in it, and not in its hash.

    # Another civilization's tool

    A tool an agent's record lists from another civilization is listed here as
    well, its owner that civilization. This civilization knows what its agents'
    records say of it and what it routed into it, and nothing of what it
    is made from but what that civilization told on the connect: its
    `template`, its `run`, its `permissions` and its `exposures` are
    absent, and it carries no tags. Its `mode` is absent as well: how
    that civilization keeps the tool running is that civilization's to know, and
    this one holds it the same way whichever it is. Its `scope` is
    `template`. It is `deployed` while a connect this civilization holds to
    it, for any agent, is open, which one is for as long as an agent
    lists the tool and the other civilization is reached."""

    id: str
    """The template, by id: the lowercase hexadecimal SHA-256 of its
    canonical bytes, as `tools` states it."""
    owner: civilization_key.Owner
    """Whose the tool is: the one agent, or nobody in particular, as its
    image's scope decides; or another civilization. See `civilization.key.Owner`."""
    mode: Mode | None = Field(default=None, exclude_if=is_none)
    """How the tool is kept running, as its image's `mode` says: lazy, run
    while anything holds it, or eager, held as well by any agent that has
    it and any connect scope open on it. See `Mode`. Absent for another
    civilization's tool."""
    scope: Scope | None = Field(default=None, exclude_if=is_none)
    """How far the tool is shared, as its image's `scope` says: one per
    agent, or one for all. See `Scope`. Another civilization's tool is always
    `template`: a tool that is one agent's own is reached from no other
    civilization."""
    created: UtcDateTime
    """When the tool was made: by the first registration that declared
    the template under this owner, or the first edit that listed it. On
    the wire an RFC 3339 timestamp in UTC."""
    creator: Creator
    """Who made it: the agent whose registration first declared the
    template under this owner, or whoever's edit first listed it. One
    `Creator`, the direct maker; the maker's own maker is on the maker's
    list item."""
    tags: list[str] = Field(default_factory=list[str], exclude_if=is_empty)
    """Its tags, sorted bytewise: what `tag` put on it and `untag` has not
    taken off. Absent when empty."""
    template: Shown | None = Field(default=None, exclude_if=is_none)
    """The template: every member of it, as it was made, and its
    `arguments` only where the request said `"arguments": true`. See
    `Shown`. With the arguments it is the bytes the id is the hash of;
    without them it is not. Absent for another civilization's tool."""
    agents: list[Attached] = Field(default_factory=list[Attached], exclude_if=is_empty)
    """The agents that have it now: every agent whose LAST registration
    declared the template under this owner, and every agent whose record
    lists it, in the order they first had it, each with how: see
    `Attached`. At most one for a tool an agent owns. Absent when empty:
    a tool nothing but a connect keeps."""
    active: bool
    """Whether it is active now: working, a call or a read the civilization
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
    run, and for another civilization's tool, which runs there."""
    permissions: list[Grant] = Field(default_factory=list[Grant], exclude_if=is_empty)
    """What its container declared it may ask of the civilization, at its
    registration when it last started: see `Grant`. Declared anew at every
    start, so it changes as the image does. Absent when empty: a tool
    whose container declared none, or has never started."""
    exposures: list[Exposure] = Field(default_factory=list[Exposure], exclude_if=is_empty)
    """What of it is reached at a public URL, as each of its template's
    exposures came to. See `Exposure`. Absent when empty."""


def key(listed: Listed) -> tuple[str, civilization_key.Owner]:
    """Keyed by the template's id and the owner, which together name the
    tool."""
    return (listed.id, listed.owner)
