"""What a client's channel request frame carries on a container FUSE
serve scope.

`Frame` is one of the nine asks, the cancel, or the tree: the
`volumes.fuse_serve` scope's channel request, byte for byte (`0`-`8` the
mount's asks, `9` the cancel, `10` the tree) answered here from a
container rather than a volume. See that module's `Frame` for every tag.

The same type rather than one of this module's own because a bridge
forwards bytes: an ask a mount makes goes to a volume or to a container
in the same frame, and nothing is re-encoded on the way. What the
request says of cancels, `CANCELS`, is a volume serve's, as the frame
is."""

from __future__ import annotations

from diverge_sdk.provider.endpoints.volumes.fuse_serve.client.channel_request import (
    CANCELS as CANCELS,
    Ask as Ask,
    Frame as Frame,
    decode as decode,
    encode as encode,
)

__all__ = ["Frame", "Ask", "CANCELS", "encode", "decode"]
