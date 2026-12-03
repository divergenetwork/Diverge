"""A run, or a FUSE serve, refused because a volume is not in the mode it meant."""

from __future__ import annotations

from diverge_sdk._model import Strict
from diverge_sdk.provider.endpoints.volumes.mode import Mode

__all__ = ["VolumeMode"]


class VolumeMode(Strict):
    """The volume a request named under one mode that is in another, and
    so refused the request. Nothing changed: the volume is in the mode
    reported here, and only a volumes edit changes it."""

    name: str
    """The name of the volume, as the request named it."""
    mode: Mode
    """The mode the volume is in."""
