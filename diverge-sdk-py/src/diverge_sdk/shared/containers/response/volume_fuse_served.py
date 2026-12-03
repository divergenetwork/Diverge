"""A run refused because of a volume it names."""

from __future__ import annotations

from diverge_sdk._model import Strict

__all__ = ["VolumeFuseServed"]


class VolumeFuseServed(Strict):
    """The volume a run request named that a FUSE serve holds at the time,
    on a provider whose `mount_and_fuse_serve` for the volume's mode
    is `false`. The first and only response of its scope, then the
    finish, with nothing fetched and nothing deployed."""

    name: str
    """The `volume_name` of the volume, as the request named it."""
