"""The container holding a connection: an agent, a tool, or a
dependency tool."""

from __future__ import annotations

from typing import Annotated

from pydantic import Field, TypeAdapter

from diverge_sdk._model import Strict
from diverge_sdk.daemon.reference.agent import Agent
from diverge_sdk.daemon.reference.dependency import Dependency
from diverge_sdk.daemon.reference.tool import Tool

__all__ = ["Container", "CONTAINER", "AgentVariant", "ToolVariant", "DependencyVariant"]


class AgentVariant(Strict):
    """An agent, as `reference.Agent` names one."""

    agent: Agent


class ToolVariant(Strict):
    """A tool, as `reference.Tool` names one."""

    tool: Tool


class DependencyVariant(Strict):
    """A dependency tool, as `reference.Dependency` names one."""

    dependency: Dependency


Container = Annotated[AgentVariant | ToolVariant | DependencyVariant, Field(union_mode="left_to_right")]
"""One container, as the database knows it: an agent or a standalone
tool on record, named once and for all (by template and index) since a
name may be absent and the daemon answers the form that always names;
or a dependency tool, by the template it runs from and whose it is, the
owner in its once-and-for-all form, see `reference.Dependency`. On the
wire one object with one member, named for the family:
`{"agent":{"template":...,"index":...}}`,
`{"tool":{"template":...,"index":...}}` or
`{"dependency":{"template":...,"owner":...}}`.

A container reaches three compartments, and holds a connection through
one of them at a time: which is the connection's own to say."""

CONTAINER: TypeAdapter[AgentVariant | ToolVariant | DependencyVariant] = TypeAdapter(Container)
