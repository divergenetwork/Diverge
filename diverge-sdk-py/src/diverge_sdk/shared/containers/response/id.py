"""The container's id."""

from __future__ import annotations

from diverge_sdk._model import Model

from .source import Source

__all__ = ["Id"]


class Id(Model):
    """What the provider decided to call this container, and where its
    image came from. An object rather than a bare string, so a provider
    has somewhere to say more of the container's identity."""

    id: str
    """The id itself: opaque, the provider's to mint, and a capability
    (holding it is what lets its runner name the container), so it is
    unguessable."""
    source: Source
    """Where the provider took the container's image from."""


