"""One agent an account holds, as the civilization holds it."""

from __future__ import annotations

from typing import Annotated

from pydantic import AfterValidator, Field

from diverge_sdk._model import Model, by_key, is_empty
from diverge_sdk.civilization._time import UtcDateTime
from diverge_sdk.civilization.creator.creator import Creator
from diverge_sdk.shared.identity import Identity
from diverge_sdk.shared.mcp.attestation.account_agent import AccountAgent

__all__ = ["Agent", "Attached", "key"]


class Attached(Model):
    """One tool attached to an agent an account holds:
    `{"connected":…}`."""

    connected: bool
    """Whether a `tools connect` for the agent is open on the tool now:
    one or more is `true`, none `false`."""


class Agent(Model):
    """One agent an account holds: the account, the agent's four members,
    the tools attached to it, when its lease ends, its tags, when it was
    created and by whom. A list sends them oldest created first.

    The agent is the Rust's `agent`, an `AccountAgent`, flattened: its
    four members are this object's own, and `agent` reads them back as
    one."""

    identity: Identity
    """The account that holds the agent, by identity."""
    civilization_issuer: str
    """The agent's civilization, by the issuer of its identity: see
    `AccountAgent.civilization_issuer`."""
    civilization_subject: str
    """The subject of that identity: see `AccountAgent.civilization_subject`."""
    template: str
    """The template the agent was made from on that civilization, by id: see
    `AccountAgent.template`."""
    index: Annotated[int, Field(ge=0, le=0xFFFF_FFFF_FFFF_FFFF)]
    """Its number among the agents that civilization made from that template:
    see `AccountAgent.index`."""
    tools: Annotated[dict[str, Attached], AfterValidator(by_key)] = Field(default_factory=dict[str, Attached], exclude_if=is_empty)
    """The tools attached to it, keyed by tool template id, sorted
    bytewise: the tools a connect for it may name, each with whether it
    is connected (see `Attached`). Absent when empty."""
    expires: UtcDateTime
    """When its lease ends, unless it is renewed first: seven days after
    it was created or last renewed. On the wire an RFC 3339 timestamp in
    UTC."""
    tags: list[str] = Field(default_factory=list[str], exclude_if=is_empty)
    """Its tags, sorted bytewise. Absent when empty."""
    created: UtcDateTime
    """When the create made it. On the wire an RFC 3339 timestamp in
    UTC."""
    creator: Creator
    """Who created it: the client, over an endpoint. One `Creator`, the
    direct maker."""

    @property
    def agent(self) -> AccountAgent:
        """The agent: the civilization it is of, its template and its index
        there, as one `AccountAgent`. The Rust's flattened member."""
        return AccountAgent(
            civilization_issuer=self.civilization_issuer,
            civilization_subject=self.civilization_subject,
            template=self.template,
            index=self.index,
        )


def key(agent: Agent) -> tuple[tuple[str, str], tuple[str, str, str, int]]:
    """Keyed by the account and the agent's four members, which do not
    change while it is listed: see `shared.listing.Keyed`."""
    return (
        (agent.identity.issuer, agent.identity.subject),
        (agent.civilization_issuer, agent.civilization_subject, agent.template, agent.index),
    )
