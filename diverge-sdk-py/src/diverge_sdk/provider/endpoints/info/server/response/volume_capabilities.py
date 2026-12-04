"""What may be done with a volume of one mode, on one provider."""

from __future__ import annotations

from diverge_sdk._model import Model

__all__ = ["VolumeCapabilities"]


class VolumeCapabilities(Model):
    """What a provider does with a volume of one `Mode`: whether one may
    be created, whether a run may mount it, whether a FUSE serve may
    hold it, and how many of each, and both, at once.

    `create` stands apart from the rest: the others say what may be done
    with a volume that is there, and it says whether one may be made. A
    provider may keep volumes of a mode and make none: every volume it
    has in the mode is one it provides.

    The mode itself says the MOST that may be done with a volume in it,
    and this says how much of that the provider does. Each member is a
    boolean, absent being `false`, and always written; every member
    `false` is a mode the provider keeps no volume in (see `kept`). The
    later ones extend the earlier: `mount_many` means nothing without
    `mount`, `fuse_serve_many` nothing without `fuse_serve`,
    `mount_and_fuse_serve` nothing without both.

    | mode | `mount_many` | `fuse_serve_many` | `mount_and_fuse_serve` |
    |------|--------------|-------------------|------------------------|
    | persistent | may | never | never |
    | ephemeral | may | may | may |
    | read only | may | may | may |"""

    create: bool = False
    """A volume of the mode may be created. Absent, a create stating the
    mode is answered `mode_unsupported`, and nothing exists."""
    mount: bool = False
    """A run may mount a volume of the mode. Absent, a run naming one is
    answered `VolumeMountUnsupported`."""
    fuse_serve: bool = False
    """A FUSE serve may hold a volume of the mode. Absent, one is
    answered `unsupported`."""
    mount_many: bool = False
    """More than one running container may mount a volume of the mode at
    once. Absent, a run that would be the second is answered
    `VolumeMounted`."""
    fuse_serve_many: bool = False
    """More than one FUSE serve may hold a volume of the mode at once.
    Absent, a serve that would be the second is answered
    `fuse_served`."""
    mount_and_fuse_serve: bool = False
    """A running container and a FUSE serve may hold a volume of the mode
    at once. Absent, the one that would join the other is refused."""

    def kept(self) -> bool:
        """Whether the provider keeps volumes of the mode at all: any
        member `true`."""
        return (
            self.create
            or self.mount
            or self.fuse_serve
            or self.mount_many
            or self.fuse_serve_many
            or self.mount_and_fuse_serve
        )
