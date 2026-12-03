"""One end of an edge: who sent, or who received."""

from __future__ import annotations

from typing import Annotated, Literal

from pydantic import Field, TypeAdapter

from diverge_sdk._model import Model

__all__ = ["Party", "PARTY", "Account", "Agent", "StandaloneTool", "DependencyTool"]

_U64 = Annotated[int, Field(ge=0, le=0xFFFF_FFFF_FFFF_FFFF)]


class Account(Model):
    """An account, or an administrator, over an endpoint: its identity,
    see `accounts`."""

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


class StandaloneTool(Model):
    """A tool made from a template: see `standalone_tools`."""

    kind: Literal["standalone_tool"] = "standalone_tool"
    template: str
    """The template it was made from, by id."""
    index: _U64
    """Its number among all tools ever made from that template, as its
    list item's origin carries it."""


class DependencyTool(Model):
    """A dependency tool: see `dependency_tools`."""

    kind: Literal["dependency_tool"] = "dependency_tool"
    template: str
    """The dependency template it runs from, by id."""
    index: _U64
    """Its number among all dependency tools ever made from that
    template, as its list item carries it."""


Party = Annotated[Account | Agent | StandaloneTool | DependencyTool, Field(discriminator="kind")]
"""One party to an `Event`, named once and for all by what never changes
and never by its name: an account by its identity, and an agent, a
standalone tool or a dependency tool by its template and its index among
those made from that template. Internally tagged on the wire by `kind`,
snake case: `{"kind":"account","issuer":...,"subject":...}`,
`{"kind":"agent","template":...,"index":...}`,
`{"kind":"standalone_tool",...}` or `{"kind":"dependency_tool",...}`.
A tool connected from another daemon is never a party: it stands as the
party that connected it."""

PARTY: TypeAdapter[Account | Agent | StandaloneTool | DependencyTool] = TypeAdapter(Party)
