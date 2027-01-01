"""Who made a thing."""

from __future__ import annotations

from typing import Annotated, Literal

from pydantic import Field, TypeAdapter

from diverge_sdk._model import Model, is_none
from diverge_sdk.civilization.key.owner import Owner
from diverge_sdk.shared.identity import Identity

__all__ = ["Creator", "CREATOR", "ClientVariant", "AgentVariant", "ToolVariant"]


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


class ToolVariant(Model):
    """A tool of the client's, one it made: `type` `tool` beside the
    members of `Tool`."""

    type: Literal["tool"] = "tool"
    template: str
    """See `Tool.template`."""
    owner: Owner
    """See `Tool.owner`."""


Creator = Annotated[ClientVariant | AgentVariant | ToolVariant, Field(discriminator="type")]
"""Who made a thing, as `creator` describes: the client, or an agent or
a tool of the client's. JSON-tagged by `type`, `client`, `agent` or
`tool`, beside the variant's own members."""

CREATOR: TypeAdapter[ClientVariant | AgentVariant | ToolVariant] = TypeAdapter(Creator)
