"""One agent, as the civilization holds it."""

from __future__ import annotations

from typing import Annotated, Literal

from pydantic import AfterValidator, Field, TypeAdapter

from diverge_sdk.civilization._time import UtcDateTime
from diverge_sdk._model import Model, by_key, is_empty, is_none
from diverge_sdk.civilization.agent_log import Provider
from diverge_sdk.civilization.creator import Creator
from diverge_sdk.civilization.endpoints.agents.edit.client.request.listing import Listing
from diverge_sdk.civilization.endpoints.civilizations.id import CivilizationId
from diverge_sdk.shared.permission.grant import Grant

__all__ = ["Agent", "Deleted", "External", "Item", "ITEM", "AgentItem", "DeletedItem", "key"]


class Agent(Model):
    """One agent of the caller's: what the civilization knows of it without
    reading its log.

    Everything here the civilization holds for the agent's life, so a list
    costs no more than the agents it names. What an agent has SAID is
    its `logs`, read separately; what it was made from is its
    template's, named by id, and the mounts it added are its create's
    and its edits', and neither is repeated here."""

    name: str | None = Field(default=None, exclude_if=is_none)
    """The name, as its create gave it, if it gave one; absent for an
    agent made with none, which is reached by its template and its index
    alone."""
    template: str
    """The template it was made from, by id: the hash a
    `templates.create` answered, and what a `templates.list` names it
    by."""
    index: Annotated[int, Field(ge=0, le=0xFFFF_FFFF_FFFF_FFFF)]
    """Its number among all agents the civilization ever made from that
    template, deleted ones included: the first made is `1`, each after is
    one more, and no number is given twice. The template and the index
    together name the agent once and for all, where a name is free again
    once the agent is deleted."""
    creator: Creator
    """Who made it: the client, over an endpoint, or the agent or the
    tool of the client's that did so through the civilization. One `Creator`,
    the direct maker; the maker's own maker is on the maker's list
    item."""
    created: UtcDateTime
    """When the create made it."""
    active: bool
    """Whether the agent is active now: working, a loop running in it.
    Whether its container is up is `deployed`."""
    last_active: UtcDateTime | None = Field(default=None, exclude_if=is_none)
    """When that last changed: the time its loop began, if one runs; the
    time its last loop ended, if not; absent for an agent that has never
    run a loop."""
    deployed: bool
    """Whether its container is up now."""
    last_deployed: UtcDateTime | None = Field(default=None, exclude_if=is_none)
    """When that last changed: the time its container came up, if it is
    up; the time it last went down, if not; absent for one never
    deployed."""
    provider: Provider | None = Field(default=None, exclude_if=is_none)
    """The provider it is deployed on, or was last; absent for an agent
    never deployed. See `Provider`."""
    logs_index: Annotated[int, Field(ge=0, le=0xFFFF_FFFF_FFFF_FFFF)]
    """The `logs_index` of its latest log item: how long its log is, and
    where a read that wants only what comes next starts. `0` for an
    empty log."""
    tools: Annotated[dict[str, Listing], AfterValidator(by_key)] = Field(default_factory=dict[str, Listing], exclude_if=is_empty)
    """The tools its record lists, each keyed by the id of its tool
    template, its value where it runs (`{}` for a tool of this civilization, or
    another civilization): what an `edit` gave it, as it stands. See `Listing`.
    Absent when empty. The `tools` list reports the same from the other
    side."""
    dependencies: list[str] = Field(default_factory=list[str], exclude_if=is_empty)
    """The tool templates its LAST registration declared, by id, in the
    order it first declared them, each once: the tools it has as
    dependencies now, as `tools` lists them from the other side. A
    registration replaces them whole. A template here may be among
    `tools` as well: the agent has that tool once. Absent when empty: an
    agent that never registered, or declared nothing."""
    permissions: list[Grant] = Field(default_factory=list[Grant], exclude_if=is_empty)
    """What its container declared it may ask of the civilization, at its
    registration when it last started: see `Grant`. Declared anew at
    every start, so it changes as the image does. Absent when empty."""
    tags: list[str] = Field(default_factory=list[str], exclude_if=is_empty)
    """Its tags, sorted bytewise: what `tag` put on it and `untag` has
    not taken off. Absent when empty."""
    external: list[External] = Field(default_factory=list["External"], exclude_if=is_empty)
    """Where it is held on other civilizations: one `External` for each civilization
    and route it lists a tool of, or still owes a delete. Absent when
    empty."""


class Deleted(Model):
    """An agent deleted here that is still held on another civilization: what is
    left of it until each of its `External` records is done with."""

    template: str
    """The template it was made from, by id."""
    index: Annotated[int, Field(ge=0, le=0xFFFF_FFFF_FFFF_FFFF)]
    """Its number among the agents made from that template."""
    external: list[External]
    """Where it is still held, each owing a delete. Never empty: an item
    with none left is removed."""


class External(Model):
    """This civilization's record of an agent held on another civilization, by this
    civilization's account there, as one of that account's `accounts agents`
    (`civilization.endpoints.accounts.agents`). The civilization keeps it in step
    with the agent: held, with exactly the tools of that civilization and route
    the agent lists, while it lists any, and deleted once it lists none.
    The rules:

    1. **In step, or pending.** `pending` is whether the other civilization is
       still to be brought in step: a sync that failed, which the civilization
       tries again, waiting 5 seconds after the first failure and twice
       as long after each that follows, to 5 minutes; and at every start
       of the agent and of the civilization.
    2. **Renewed.** A record in step is renewed at the civilization's start and
       every 24 hours after. One whose lease ends before it is renewed is
       dropped here as it is there; the next sync makes it again where
       the agent still lists a tool of that civilization."""

    civilization: CivilizationId
    """The civilization record the agent is held through."""
    route: list[CivilizationId] = Field(default_factory=list[CivilizationId], exclude_if=is_empty)
    """The route beyond it, as the agent's tool entries name it. Absent
    when empty."""
    expires: UtcDateTime | None = Field(default=None, exclude_if=is_none)
    """When its lease there ends, as that civilization last answered. Absent
    before the first answer."""
    pending: bool
    """Whether the other civilization is still to be brought in step: rule 1."""
    error: str | None = Field(default=None, exclude_if=is_none)
    """Why the last attempt failed, in words, while `pending`. Absent
    otherwise."""


class _AgentKind(Model):
    kind: Literal["agent"] = "agent"


class _DeletedKind(Model):
    kind: Literal["deleted"] = "deleted"


class AgentItem(Agent, _AgentKind):
    """An agent: `{"kind":"agent",...}`, the members of `Agent` beside
    the tag. The Rust's `Item::Agent`."""

    def agent(self) -> AgentItem:
        """The agent, where the item is one that is not deleted: this
        one."""
        return self


class DeletedItem(Deleted, _DeletedKind):
    """An agent deleted, still held elsewhere: `{"kind":"deleted",...}`,
    the members of `Deleted` beside the tag. The Rust's
    `Item::Deleted`."""

    def agent(self) -> None:
        """The agent, where the item is one that is not deleted: none
        here."""
        return None


Item = Annotated[AgentItem | DeletedItem, Field(discriminator="kind")]
"""One item of an agents list or get: an agent, or what is left of one
deleted that is still held elsewhere. Tagged `kind`:
`{"kind":"agent",...}` or `{"kind":"deleted",...}`."""

ITEM: TypeAdapter[AgentItem | DeletedItem] = TypeAdapter(Item)


def key(item: AgentItem | DeletedItem) -> tuple[str, int]:
    """Keyed by the template and the index, which together name the
    agent once and for all; the name is not in it. A deleted agent's
    index is never given again, so the two kinds never share a key."""
    return (item.template, item.index)
