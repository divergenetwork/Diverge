"""What a client's channel request frame carries on a FUSE serve scope.

`Frame` is one of the nine asks, the cancel, or the tree: the
`volumes.fuse_serve` scope's channel request, byte for byte (`0`-`8` the
mount's asks, `9` the cancel, `10` the tree) answered here by the proxy
from the container's filesystem. See that module's `Frame` for every
tag.

Named here rather than re-defined because this module is real: the path
says this scope's channel request lives here, and it does. One type
rather than two because the whole point is that a relay forwards bytes:
the provider hands the proxy the caller's channel request as it
arrived, and nothing is re-encoded on the way. What the request says of
cancels, `CANCELS`, is the provider's, as the frame is."""

from __future__ import annotations

from diverge_sdk.provider.endpoints.volumes.fuse_serve.client.channel_request import (
    CANCELS as CANCELS,
    Ask as Ask,
    Frame as Frame,
    decode as decode,
    encode as encode,
)

__all__ = ["Frame", "Ask", "CANCELS", "encode", "decode"]
