"""Who made a thing."""

from __future__ import annotations

from typing import Annotated, Literal

from pydantic import Field, TypeAdapter

from diverge_sdk._model import Model, Strict, is_none
from diverge_sdk.shared.identity import Identity

from .tool import Dependency, Record

__all__ = ["Creator", "CREATOR", "ClientVariant", "AgentVariant", "ToolRecordVariant", "ToolDependencyVariant"]


class ClientVariant(Model):
    """The client itself, over an endpoint: `type` `client` beside the
    members of `Client`."""

    type: Literal["client"] = "client"
    identity: Identity
    """See `Client.identity`."""


class AgentVariant(Model):
    """An agent of the client's: `type` `agent` beside the members of
    `Agent`."""

    type: Literal["agent"] = "agent"
    template: str
    """See `Agent.template`."""
    index: Annotated[int, Field(ge=0, le=0xFFFF_FFFF_FFFF_FFFF)]
    """See `Agent.index`."""
    name: str | None = Field(default=None, exclude_if=is_none)
    """See `Agent.name`."""


class ToolRecordVariant(Strict):
    """A tool the client made from a template: `type` `tool` beside the
    `Tool`'s own tag, `record`."""

    type: Literal["tool"] = "tool"
    record: Record


class ToolDependencyVariant(Strict):
    """A dependency tool: `type` `tool` beside the `Tool`'s own tag,
    `dependency`."""

    type: Literal["tool"] = "tool"
    dependency: Dependency


Creator = Annotated[
    ClientVariant | AgentVariant | ToolRecordVariant | ToolDependencyVariant,
    Field(union_mode="left_to_right"),
]
"""Who made a thing, as `creator` describes: the client, or an agent or
a tool of the client's. JSON-tagged by `type`, `client`, `agent` or
`tool`, beside the variant's own members: a tool's own external tag,
`record` or `dependency`, beside the `type`, as serde writes a newtype
variant of an externally tagged enum inside an internally tagged one."""

CREATOR: TypeAdapter[ClientVariant | AgentVariant | ToolRecordVariant | ToolDependencyVariant] = TypeAdapter(Creator)
