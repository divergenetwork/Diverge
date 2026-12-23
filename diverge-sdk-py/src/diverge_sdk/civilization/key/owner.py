"""Whose a tool is: one agent's, nobody's, or another civilization's."""

from __future__ import annotations

from typing import Literal

from pydantic import TypeAdapter

from diverge_sdk._model import Strict
from diverge_sdk.civilization.reference.remote import Remote

from .agent import Agent

__all__ = ["Owner", "OWNER", "AgentVariant", "Civilization"]


class AgentVariant(Strict):
    """The one agent, once and for all: a tool whose template's image's
    `scope` is `instance`. `{"agent":{...}}`."""

    agent: Agent


class Civilization(Strict):
    """Another civilization: see `Remote`. `{"civilization":{"civilization":...}}`."""

    civilization: Remote


Owner = AgentVariant | Literal["template"] | Civilization
"""Whose a tool is, as the civilization answers it: the one agent it is for,
once and for all, where its image's `scope` is `instance`; nobody in
particular (`"template"`), where it is `template`; or another civilization,
for a tool that civilization runs: that civilization and the way to it, as the
request that listed it named them; such a tool is nobody's in
particular there. Externally tagged on the wire, snake case:
`{"agent":{"template":...,"index":...}}`, the string `"template"`, or
`{"civilization":{"civilization":...}}`."""

OWNER: TypeAdapter[AgentVariant | Literal["template"] | Civilization] = TypeAdapter(Owner)
