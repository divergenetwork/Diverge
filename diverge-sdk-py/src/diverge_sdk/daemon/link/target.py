"""What a link is to."""

from __future__ import annotations

from dataclasses import dataclass

from diverge_sdk.shared.identity import Identity

from .tab import Tab

__all__ = [
    "Target",
    "Agent",
    "Account",
    "AgentVariant",
    "StandaloneTool",
    "ConnectedStandaloneTool",
    "DependencyTool",
]


@dataclass(frozen=True)
class Agent:
    """An agent, once and for all: its template and its index."""

    template: str
    """The template the agent was made from, by id."""
    index: int
    """Its number among the agents ever made from that template."""


@dataclass(frozen=True)
class Account:
    """An account, by its identity."""

    identity: Identity

    def family(self) -> str:
        """The family's word, as a link writes it."""
        return "accounts"

    def has(self, tab: Tab) -> bool:
        """Whether a thing of this kind has the tab: rule 4."""
        return tab == "logs"


@dataclass(frozen=True)
class AgentVariant:
    """An agent. The Rust's `Target::Agent`."""

    agent: Agent

    def family(self) -> str:
        """The family's word, as a link writes it."""
        return "agents"

    def has(self, tab: Tab) -> bool:
        """Whether a thing of this kind has the tab: rule 4."""
        return tab != "frontend"


@dataclass(frozen=True)
class StandaloneTool:
    """A standalone tool, by its template and its index."""

    template: str
    """The tool template, by id."""
    index: int
    """Its number among the tools ever made from that template."""

    def family(self) -> str:
        """The family's word, as a link writes it."""
        return "standalone-tools"

    def has(self, tab: Tab) -> bool:
        """Whether a thing of this kind has the tab: rule 4."""
        return True


@dataclass(frozen=True)
class ConnectedStandaloneTool:
    """A connected tool: another daemon's standalone tool, held on the
    daemon the link is read against."""

    daemon: str
    """The daemon the tool is on, by the ID of the record the daemon the
    link is read against keeps of it."""
    template: str
    """The tool's template on that daemon, by id."""
    tool_index: int
    """The tool's index on that daemon."""
    index: int
    """Its number among the connected tools ever held from that tool."""

    def family(self) -> str:
        """The family's word, as a link writes it."""
        return "connected-standalone-tools"

    def has(self, tab: Tab) -> bool:
        """Whether a thing of this kind has the tab: rule 4."""
        return tab == "logs"


@dataclass(frozen=True)
class DependencyTool:
    """A dependency tool, by its template and whose it is."""

    template: str
    """The dependency template, by id."""
    agent: Agent | None
    """The one agent it is for, where its scope is `instance`; `None`
    where its scope is `template`."""

    def family(self) -> str:
        """The family's word, as a link writes it."""
        return "dependency-tools"

    def has(self, tab: Tab) -> bool:
        """Whether a thing of this kind has the tab: rule 4."""
        return True


Target = Account | AgentVariant | StandaloneTool | ConnectedStandaloneTool | DependencyTool
"""The thing a link is to, named once and for all: rule 3 of `link`.
Each variant has the Rust's `family()` and `has(tab)`: whether a thing of
this kind has the tab. Whether this one does is found when the link is
pressed."""
