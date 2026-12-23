"""One volume of the agent's provider made visible inside its
container."""

from __future__ import annotations

from typing import Annotated

from pydantic import Field

from diverge_sdk._model import Model, is_none
from diverge_sdk.provider.endpoints.volumes.mode import Mode

__all__ = ["VolumeMount"]


class VolumeMount(Model):
    """A volume of the provider the agent is pinned to, mounted into the
    agent's container. Named on the create's `Provider`, never on the
    create itself: a volume is one provider's, and so is an agent that
    mounts one. A volume of any other provider reaches the container as a
    `FuseMount`, served across by the civilization. Host side first, then the
    container side: source before destination.

    The host side is a name and an offset because a host path is not
    something a caller is allowed to state: `volume_name` is a volume's
    name as it was published, and `volume_relative_path` descends from
    wherever that maps to, components only, so `..` is a name and not an
    instruction, and a caller cannot escape upward.

    What becomes of the changes is the volume's own `Mode`, stated when
    the volume was made and changed only by an edit of it; a mount only
    states which mode it means the volume to have. So is how many may
    hold it: any number for an ephemeral or a read-only volume, one at a
    time for a persistent one."""

    volume_name: str
    """Which volume, by the name the provider's listing gives it. Naming
    it takes the `mount` grant over it: see `civilization.grant`."""
    volume_relative_path: list[str]
    """How far into that volume to start, as path components relative to
    it. Empty mounts the volume itself, the common case; anything else
    mounts a subdirectory of it."""
    volume_mode: Mode
    """The mode the volume is meant to be in: `persistent`, it keeps what
    is written into it; `ephemeral`, every change is discarded afterwards;
    `read_only`, nothing changes it. The mode is the volume's own, on its
    provider; this states which mode this mount means the volume to have.
    A volume in another mode refuses the run, which is the agent's or
    tool's start error."""
    overlay_disk: Annotated[int, Field(ge=0, le=0xFFFF_FFFF_FFFF_FFFF)] | None = Field(default=None, exclude_if=is_none)
    """The most bytes the mount's own layer may hold, for an ephemeral
    volume: present exactly when `volume_mode` is `ephemeral`, absent
    otherwise, and a mount that has it or lacks it the other way round is
    the create's error. The provider sets the bytes aside for the
    container's life, out of the one capacity the container's `disk` is
    set aside from, and refuses the run when it cannot; a write that would
    take the layer past them fails. `0` is a volume nothing can be written
    into."""
    container_path: list[str]
    """Where it appears inside the container, as path components from the
    container's root. Empty means the root itself, which is refused: the
    image's own filesystem is there."""
