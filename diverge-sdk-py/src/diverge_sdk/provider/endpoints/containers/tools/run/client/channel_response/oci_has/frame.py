"""What a client's response frame carries on an oci has channel.

Whether the caller holds the image, and under what name. See `shared.containers.oci.has.response.Frame`.

The shared type under this scope's own path, because this module is
real: the path says this scope's answer lives here, and it does."""

from diverge_sdk.shared.containers.oci.has.response.frame import Frame, decode, encode

__all__ = ["Frame", "encode", "decode"]
