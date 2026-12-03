"""One agent that depends on a dependency tool."""

from __future__ import annotations

from datetime import datetime

from diverge_sdk._model import Model
from diverge_sdk.daemon import key as daemon_key

__all__ = ["Attached"]


class Attached(Model):
    """One agent whose last registration declared the tool's template, and
    when it last did. An instance tool has at most one, its owner; a
    template-scoped tool every agent that declares it."""

    agent: daemon_key.Agent
    """The agent, by its `daemon.key`: its template and its index, with
    its name beside when it has one."""
    declared: datetime
    """When the agent's registration last declared the template. On the
    wire an RFC 3339 timestamp in UTC. Every registration that declares it
    moves this forward; one that leaves it out takes the agent off the
    tool."""
