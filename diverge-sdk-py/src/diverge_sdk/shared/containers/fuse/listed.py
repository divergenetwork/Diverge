"""One entry of a directory, as a caller answers a listing with it."""

from __future__ import annotations

from diverge_sdk._model import Model

from .entry import Kind

__all__ = ["Listed"]


class Listed(Model):
    """One entry of a listed directory, owned: what a `readdir` shows, as
    a caller's server or a provider's volume answers a `list` before it
    is an `Entry` on the wire."""

    name: str
    """Its name in the directory."""
    kind: Kind
    """What it is."""
