"""A run refused because of a volume it names."""

from __future__ import annotations

from diverge_sdk._model import Strict

__all__ = ["VolumeMounted"]


class VolumeMounted(Strict):
    """The volume a run request named that a running container has mounted
    at the time, on a provider whose `mount_many` for the volume's
    mode is `false`. The first and only response of its scope, then
    the finish, with nothing fetched and nothing deployed."""

    name: str
    """The `volume_name` of the volume, as the request named it."""
