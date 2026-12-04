"""What a client sends back during a push, one module per kind of channel
the daemon opens: the provider push's own answers, byte for byte,
since the daemon carries each to the provider as the client wrote it.
`oci_manifest` and `oci_blob` hand the image over, and `oci_prove`
proves the client holds it."""

from diverge_sdk._lazy import submodules
from diverge_sdk.provider.endpoints.images.push.client.channel_response import (
    oci_blob as oci_blob,
    oci_manifest as oci_manifest,
    oci_prove as oci_prove,
)

__getattr__, __dir__ = submodules(__name__, ())
