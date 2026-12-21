"""The client as a creator."""

from __future__ import annotations

from pydantic import Field

from diverge_sdk._model import Model, is_none
from diverge_sdk.shared.identity import Identity
from diverge_sdk.shared.via import Via

__all__ = ["Client"]


class Client(Model):
    """The client itself: what made a thing over an endpoint, and what
    every agent and tool of the client's descends from, one maker at a
    time."""

    identity: Identity
    """The account the create was served for: its identity, see
    `accounts`."""
    via: Via | None = Field(default=None, exclude_if=is_none)
    """Whom the account asked for, where the request came with a `via`:
    see `Via`. Absent, itself."""
