"""What a provider does, of everything the specification lets a provider
do."""

from __future__ import annotations

from pydantic import Field

from diverge_sdk._model import Model, is_none

from ....volumes.mode import Mode
from .connections_capabilities import ConnectionsCapabilities
from .containers_capabilities import ContainersCapabilities
from .discovery_capabilities import DiscoveryCapabilities
from .expose_capabilities import ExposeCapabilities
from .images_capabilities import ImagesCapabilities
from .messages_capabilities import MessagesCapabilities
from .volume_capabilities import VolumeCapabilities

__all__ = ["Capabilities"]


class Capabilities(Model):
    """Which of the specification's optional parts this provider serves.

    Every provider serves every endpoint's wire (it reads every request
    and answers it) but not every provider does everything a request may
    ask: one runs no containers, one has no Store, one pulls from no
    registry, one keeps volumes of some modes only, one lists no
    identities, one relays no daemon connections, one relays no
    messages, one exposes nothing. Each such part is one member here,
    and a request past it is not a failure but a refusal the endpoint
    has a variant of its own for. Flat, and tolerant: a member absent is
    the capability absent; a member a reader does not know is ignored.
    `images` and the three volume modes are always written; the rest
    only where held out."""

    containers: ContainersCapabilities | None = Field(default=None, exclude_if=is_none)
    """The provider runs containers, and for which platforms. Absent, it
    runs none, and each run answers `unsupported`."""
    images: ImagesCapabilities = Field(default_factory=ImagesCapabilities)
    """What the provider does with images: see `ImagesCapabilities`."""
    volumes_persistent: VolumeCapabilities = Field(default_factory=VolumeCapabilities)
    """What may be done with a volume in the `persistent` mode."""
    volumes_ephemeral: VolumeCapabilities = Field(default_factory=VolumeCapabilities)
    """What may be done with a volume in the `ephemeral` mode."""
    volumes_read_only: VolumeCapabilities = Field(default_factory=VolumeCapabilities)
    """What may be done with a volume in the `read_only` mode."""
    discovery: DiscoveryCapabilities | None = Field(default=None, exclude_if=is_none)
    """The provider lists the identities announced on it. Absent,
    `daemons.announce` and `daemons.list` each answer `unsupported`."""
    connections: ConnectionsCapabilities | None = Field(default=None, exclude_if=is_none)
    """The provider relays daemon connections between the identities
    connected to it. Absent, `daemons.accept` and `daemons.connect` each
    answer `unsupported`."""
    messages: MessagesCapabilities | None = Field(default=None, exclude_if=is_none)
    """The provider relays messages between the identities connected to
    it, at no more than this rate. Absent, `daemons.listen` and
    `daemons.message` each answer `unsupported`."""
    expose: ExposeCapabilities | None = Field(default=None, exclude_if=is_none)
    """The provider serves, to the public, what the identities connected
    to it expose. Absent, `expose.url` and `expose.run` each answer
    `unsupported`."""

    def volumes(self) -> bool:
        """Whether the provider keeps volumes at all: any mode among the
        three. `False` is every volume endpoint answering
        `unsupported`."""
        return self.volumes_persistent.kept() or self.volumes_ephemeral.kept() or self.volumes_read_only.kept()

    def volume(self, mode: Mode) -> VolumeCapabilities | None:
        """What may be done with a volume of `mode` here: `None` for a
        mode the provider keeps no volumes in (every member `false`)."""
        found = {
            "persistent": self.volumes_persistent,
            "ephemeral": self.volumes_ephemeral,
            "read_only": self.volumes_read_only,
        }[mode]
        return found if found.kept() else None
