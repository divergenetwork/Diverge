"""Naming a volume: its provider, and its name there."""

from __future__ import annotations

from diverge_sdk._model import Model
from diverge_sdk.shared.identity import Identity

__all__ = ["Volume"]


class Volume(Model):
    """One volume: the provider that holds it, by the civilization's
    `Identity` for it, and the name that provider lists it under. A
    volume is a provider's own and has no name anywhere else, so the
    pair is the whole of how one is named, on every request that acts on
    one and in every place one is mounted. One JSON object,
    `{"provider":...,"name":...}`."""

    provider: Identity
    """The provider, by its identity: see `agent_log.Identity`."""
    name: str
    """The name the provider lists the volume under, as a `volumes.list`
    reports it; compared and not read."""
