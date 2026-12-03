"""What a server's channel response frame carries on a container FUSE
serve's filetree channel.

`Frame` is one change on the served subtree, or the news that the tree
cannot be watched: the `volumes.fuse_serve` filetree frame, byte for
byte (`0` a `shared.filetree` frame, `1` an error) relayed here from the
container's proxy as it came. See that module's `Frame` for the encoding
and how the channel ends.

# The tree is the container's

Where a volume FUSE serve's stream shows the volume as that FUSE serve
sees it, this one shows the subtree as the container holds it: the
snapshot is the directory the request named, less what the proxy leaves
out of every tree, and the changes after it are every change in the
subtree (this FUSE serve's own asks, and whatever the program running in
the container does) as the proxy watches them. A directory the proxy
could not watch is in the snapshot with `changes` false, and no change
under it is sent.

The same type rather than one of this module's own, because the frame is
relayed as it came."""

from __future__ import annotations

from diverge_sdk.provider.endpoints.volumes.fuse_serve.server.channel_response.filetree import (
    FRAME as FRAME,
    Frame as Frame,
    decode as decode,
    encode as encode,
)

__all__ = ["Frame", "FRAME", "encode", "decode"]
