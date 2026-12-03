"""Whose a dependency tool is: one agent's, or everyone's."""

from __future__ import annotations

from typing import Literal

from pydantic import TypeAdapter

from diverge_sdk._model import Strict

from .agent import Agent

__all__ = ["Owner", "OWNER", "AgentVariant"]


class AgentVariant(Strict):
    """The one agent, once and for all: a tool whose template's `scope`
    is `instance`. `{"agent":{...}}`."""

    agent: Agent


Owner = AgentVariant | Literal["template"]
"""Whose a dependency tool is, as its image's `scope` named it: the one
agent it is for, where the `scope` is `instance`, or nobody in
particular (`"template"`), every agent that declares it being attached
to the one. Externally tagged on the wire, snake case:
`{"agent":{"template":...,"index":...}}`, or the string `"template"`."""

OWNER: TypeAdapter[AgentVariant | Literal["template"]] = TypeAdapter(Owner)
