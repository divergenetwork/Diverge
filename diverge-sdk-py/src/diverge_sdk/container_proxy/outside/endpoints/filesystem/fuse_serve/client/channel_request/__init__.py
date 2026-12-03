"""The channels the server opens on the proxy during a serve: the nine
asks, the cancel, and the tree. See `Frame`.

The asks are the proxy's own frames (the ones a mount opens on its
scope, going the other way) and the frame is the `volumes.fuse_serve`
scope's very frame, so a provider relaying a container FUSE serve
forwards each ask as it is: `Path`, `Read`, `Write`, `Rename`,
`Truncate` and `Setattr` are the mount's."""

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
