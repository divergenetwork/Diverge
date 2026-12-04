"""A run refused because of a volume it names."""

from __future__ import annotations

from diverge_sdk._model import Strict

__all__ = ["VolumeMountUnsupported"]


class VolumeMountUnsupported(Strict):
    """The volume a run request named whose mode the provider does not
    mount into containers at all: its `mount` for the mode is
    `false`. The first and only response of its scope, then the
    finish, with nothing fetched and nothing deployed."""

    name: str
    """The `volume_name` of the volume, as the request named it."""
