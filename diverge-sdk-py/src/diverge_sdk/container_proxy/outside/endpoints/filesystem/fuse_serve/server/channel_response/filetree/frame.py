"""What a server's channel response frame carries on a FUSE serve's
filetree channel.

One change on the served subtree, or the news that the tree cannot be
watched: the `volumes.fuse_serve` filetree frame, byte for byte (`0` a
`shared.filetree` frame, `1` an error) which is what a provider relays
to the caller of a container FUSE serve as it came.

The tree is the container's. The snapshot is the directory the request
named, less what the proxy leaves out of every tree, and the changes
after it are every change in the subtree (the FUSE serve's own asks, and
whatever the program beside the proxy does) watched as a `tree` scope
watches the container's root: the watch armed before the walk, a
directory the proxy could not watch in the snapshot with `changes`
false, and lost events answered by a fresh snapshot. Every `path` is
components from the subtree's root."""

from __future__ import annotations

from diverge_sdk.provider.endpoints.volumes.fuse_serve.server.channel_response.filetree import (
    Frame as Frame,
    encode as encode,
    decode as decode,
)

__all__ = ["Frame", "encode", "decode"]
