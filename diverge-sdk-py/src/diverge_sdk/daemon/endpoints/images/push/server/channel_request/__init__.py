"""What the daemon asks a client for while a provider takes a pushed
image from it: the provider push's own asks — a manifest, a blob, the
proof — byte for byte, since the daemon opens each on the client's
scope as the provider wrote it. See `Frame` for the three and the
order they come in."""

from diverge_sdk._lazy import submodules
from diverge_sdk.provider.endpoints.images.push.server.channel_request.frame import (
    FRAME as FRAME,
    Frame as Frame,
    OciBlob as OciBlob,
    OciManifest as OciManifest,
    OciProve as OciProve,
    decode as decode,
    encode as encode,
)

__getattr__, __dir__ = submodules(__name__, ())
