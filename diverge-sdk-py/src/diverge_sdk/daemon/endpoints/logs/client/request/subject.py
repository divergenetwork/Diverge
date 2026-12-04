"""Whose log a request reads."""

from __future__ import annotations

from typing import Annotated, Literal

from pydantic import Field, TypeAdapter

from diverge_sdk._model import Model, Strict
from diverge_sdk.daemon.endpoints.accounts.reference import Reference
from diverge_sdk.daemon.reference.agent import AgentName, AgentTemplateIndex
from diverge_sdk.daemon.reference.connected_standalone_tool import (
    ConnectedStandaloneToolDaemonToolIndex,
    ConnectedStandaloneToolName,
)
from diverge_sdk.daemon.reference.dependency import Dependency
from diverge_sdk.daemon.reference.tool import ToolName, ToolTemplateIndex
from diverge_sdk.shared.identity import Identity

__all__ = [
    "Subject",
    "SUBJECT",
    "AgentByName",
    "AgentByTemplateIndex",
    "StandaloneToolByName",
    "StandaloneToolByTemplateIndex",
    "ConnectedStandaloneToolByName",
    "ConnectedStandaloneToolByDaemonToolIndex",
    "DependencyTool",
    "Account",
    "Admin",
]


class _AgentTag(Strict):
    type: Literal["agent"] = "agent"


class _StandaloneToolTag(Strict):
    type: Literal["standalone_tool"] = "standalone_tool"


class _ConnectedStandaloneToolTag(Strict):
    type: Literal["connected_standalone_tool"] = "connected_standalone_tool"


class _DependencyToolTag(Model):
    type: Literal["dependency_tool"] = "dependency_tool"


class _AccountTag(Model):
    type: Literal["account"] = "account"


class _AdminTag(Model):
    type: Literal["admin"] = "admin"


class AgentByName(AgentName, _AgentTag):
    """An agent's log, the agent by its name: see `daemon.agent_log`.
    The variant `Subject::Agent` over `reference.Agent`'s by-name form,
    `{"type":"agent","name":...}`."""


class AgentByTemplateIndex(AgentTemplateIndex, _AgentTag):
    """An agent's log, the agent by its template and its index."""


class StandaloneToolByName(ToolName, _StandaloneToolTag):
    """A standalone tool's log, the tool by its name: see
    `daemon.tool_log`."""


class StandaloneToolByTemplateIndex(ToolTemplateIndex, _StandaloneToolTag):
    """A standalone tool's log, the tool by its template and its index."""


class ConnectedStandaloneToolByName(ConnectedStandaloneToolName, _ConnectedStandaloneToolTag):
    """A connected tool's log (every call and read this daemon routed into
    another daemon's tool held here), the tool by its name: see
    `daemon.tool_log`. Read under the connected standalone tools family's
    `logs` grant."""


class ConnectedStandaloneToolByDaemonToolIndex(ConnectedStandaloneToolDaemonToolIndex, _ConnectedStandaloneToolTag):
    """A connected tool's log, the tool by its daemon, its tool there and
    its index."""


class DependencyTool(Dependency, _DependencyToolTag):
    """A dependency tool's log: see `daemon.tool_log`."""


class Account(Reference, _AccountTag):
    """An account's command log: see `daemon.command_log`. Read under the
    accounts family's `logs` grant."""


class Admin(Identity, _AdminTag):
    """An administrator's command log, by the identity the daemon's
    configuration names: see `daemon.command_log`. Read by administrators
    alone."""


Subject = Annotated[
    AgentByName
    | AgentByTemplateIndex
    | StandaloneToolByName
    | StandaloneToolByTemplateIndex
    | ConnectedStandaloneToolByName
    | ConnectedStandaloneToolByDaemonToolIndex
    | DependencyTool
    | Account
    | Admin,
    Field(union_mode="left_to_right"),
]
"""Whose log: `type` naming the kind, and beside it the members of the
reference its family names it by: `{"type":"agent","name":"alice"}`,
`{"type":"account","issuer":...,"subject":...}`. Internally tagged over
references that are themselves one of two shapes, so each kind is one
class per shape, the tag first, as serde writes it."""

SUBJECT: TypeAdapter[
    AgentByName
    | AgentByTemplateIndex
    | StandaloneToolByName
    | StandaloneToolByTemplateIndex
    | ConnectedStandaloneToolByName
    | ConnectedStandaloneToolByDaemonToolIndex
    | DependencyTool
    | Account
    | Admin
] = TypeAdapter(Subject)
