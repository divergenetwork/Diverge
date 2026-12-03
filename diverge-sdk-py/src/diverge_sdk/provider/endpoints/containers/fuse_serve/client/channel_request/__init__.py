"""The channels a client opens on a container FUSE serve scope: the nine
asks, the cancel, and the tree. See `Frame`.

The asks are the proxy's own frames (the ones a mount opens on its
scope, with no mount id, because the scope is the subtree as the mount
scope is the mount) and the frame is the `volumes.fuse_serve` scope's
very frame, so a caller bridging a mount to a container forwards each
ask as it is, exactly as it would to a volume: `Path`, `Read`, `Write`,
`Rename`, `Truncate` and `Setattr` are theirs."""

from diverge_sdk._lazy import submodules
from diverge_sdk.container_proxy.outside.endpoints.fuse.mount.server.channel_request import (
    Path as Path,
    Read as Read,
    Rename as Rename,
    Setattr as Setattr,
    Truncate as Truncate,
    Write as Write,
)

from .frame import *  # noqa: F403

__getattr__, __dir__ = submodules(__name__, ())
