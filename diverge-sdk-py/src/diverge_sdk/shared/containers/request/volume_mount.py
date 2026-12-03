"""One volume made visible inside a container."""

from __future__ import annotations

from typing import Annotated

from pydantic import Field

from diverge_sdk._model import Model, is_none
from diverge_sdk.provider.endpoints.volumes.mode import Mode

__all__ = ["VolumeMount"]


class VolumeMount(Model):
    """A volume from a listing, mounted into the container. The host side
    is a name a listing gave and an offset of components from it, never
    a host path, so a caller reaches a subdirectory of something it was
    offered and nothing else: a provider never validates a path, it
    resolves a name it handed out. The mount STATES the mode it means
    the volume to have, and a volume in another mode refuses the whole
    run."""

    volume_name: str
    """Which offered volume, by the name a listing gave it."""
    volume_relative_path: list[str]
    """How far into that volume to start, as path components relative to
    it; empty mounts the volume itself."""
    mode: Mode
    """The mode the mount means the volume to have: `persistent`,
    `ephemeral` or `read_only`."""
    overlay_disk: Annotated[int, Field(ge=0, le=0xFFFF_FFFF_FFFF_FFFF)] | None = Field(default=None, exclude_if=is_none)
    """The most bytes the mount's own layer may hold, for an ephemeral
    volume: present exactly when `mode` is `ephemeral`; reserved for the
    container's life; a write past it fails as on a full disk; one
    layer, and one number, for each mount."""
    container_path: list[str]
    """Where it appears inside the container, as path components from
    its root."""
