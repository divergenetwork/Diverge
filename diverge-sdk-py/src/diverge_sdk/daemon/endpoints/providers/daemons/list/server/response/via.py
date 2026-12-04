"""One route to a listed identity: a provider that lists it, and where."""

from __future__ import annotations

from ipaddress import IPv4Address, IPv6Address

from pydantic import Field

from diverge_sdk._model import Model, is_none
from diverge_sdk.shared.identity import Identity

__all__ = ["Via"]


class Via(Model):
    """One provider whose `daemons.list` holds the identity, with where that
    provider holds its connection: what a `daemons` record's filters
    choose among."""

    provider: Identity
    """The provider, by its identity."""
    ip: IPv4Address | IPv6Address
    """The other end of the identity's connection to the provider: the IP it
    dialled the provider from, or the IP the provider reached it at."""
    address: str | None = Field(default=None, exclude_if=is_none)
    """The dial target the provider dialled the identity at, as the
    provider's configuration writes it — a `host:port` or a URL — when the
    provider dialled it; absent when it dialled the provider."""
    listening: bool
    """Whether the identity listens for messages through the provider: a
    `providers.daemons.message` to it goes only through a provider where
    it listens."""
