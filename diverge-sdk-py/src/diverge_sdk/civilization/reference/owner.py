"""Whose a tool is: one agent's, nobody's, or another civilization's."""

from __future__ import annotations

from typing import Literal

from pydantic import TypeAdapter

from diverge_sdk._model import Strict

from .agent import Agent
from .remote import Remote

__all__ = ["Owner", "OWNER", "AgentVariant", "Civilization"]


class AgentVariant(Strict):
    """The one agent: a tool whose template's image's `scope` is
    `instance`. `{"agent":...}`."""

    agent: Agent


class Civilization(Strict):
    """Another civilization: a tool that civilization runs, reached over its
    `tools.connect`. `{"civilization":{"civilization":...}}`. See `Remote`."""

    civilization: Remote


Owner = AgentVariant | Literal["template"] | Civilization
"""Whose a tool is. A tool of this civilization is whose its image's `scope`
says: the one agent it is for, where the `scope` is `instance`, or
nobody in particular (`"template"`), where it is `template`, every agent
that has it being served the one, of which the template has at most one.
A tool another civilization runs is that civilization's: see `Remote`. The agent is
named either way, by name or once and for all: see `Agent`. Externally
tagged on the wire, snake case: `{"agent":{"name":...}}` or
`{"agent":{"template":...,"index":...}}`, the string `"template"`, or
`{"civilization":{"civilization":...}}`. The civilization answers the once-and-for-all
form, as `key.Owner`."""

OWNER: TypeAdapter[AgentVariant | Literal["template"] | Civilization] = TypeAdapter(Owner)
