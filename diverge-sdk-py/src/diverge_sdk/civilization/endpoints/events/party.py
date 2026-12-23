"""One end of an edge: who sent, or who received."""

from __future__ import annotations

from typing import Annotated, Literal

from pydantic import Field, TypeAdapter

from diverge_sdk._model import Model
from diverge_sdk.civilization.key.owner import Owner

__all__ = ["Party", "PARTY", "Account", "Agent", "Tool"]

_U64 = Annotated[int, Field(ge=0, le=0xFFFF_FFFF_FFFF_FFFF)]


class Account(Model):
    """An account, or an administrator, over an endpoint: its identity,
    see `accounts`. A receiver where a tool of this civilization's asked an
    agent of the account's over a connect the account holds to it."""

    kind: Literal["account"] = "account"
    issuer: str
    """The identity's issuer."""
    subject: str
    """The identity's subject."""


class Agent(Model):
    """An agent: see `agents`."""

    kind: Literal["agent"] = "agent"
    template: str
    """The template it was made from, by id."""
    index: _U64
    """Its number among all agents ever made from that template, as its
    list item carries it."""


class Tool(Model):
    """A tool: see `tools`."""

    kind: Literal["tool"] = "tool"
    template: str
    """The tool template it was made from, by id."""
    owner: Owner
    """Whose it is: the agent, nobody in particular, or another civilization:
    a tool an agent here lists from it, which is called by that agent
    and may ask it something. The agent's name is not carried: a party
    is told apart by what never changes."""


Party = Annotated[Account | Agent | Tool, Field(discriminator="kind")]
"""One party to an `Event`, named once and for all by what never changes
and never by its name: an account by its identity, an agent by its
template and its index among those made from that template, and a tool
by its template and whose it is. Internally tagged on the wire by
`kind`, snake case: `{"kind":"account","issuer":...,"subject":...}`,
`{"kind":"agent","template":...,"index":...}`,
`{"kind":"tool","template":...,"owner":...}`. Another civilization's tool,
which an agent here lists, is a party as any tool is: its owner the
civilization it is on."""

PARTY: TypeAdapter[Account | Agent | Tool] = TypeAdapter(Party)
