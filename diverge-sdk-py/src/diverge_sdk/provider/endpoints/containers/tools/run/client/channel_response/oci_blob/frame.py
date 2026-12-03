"""What a client's response frame carries on an oci blob channel.

One chunk of a blob the caller holds. See `shared.containers.oci.blob.response.Frame`.

The shared type under this scope's own path, because this module is
real: the path says this scope's answer lives here, and it does."""

from diverge_sdk.shared.containers.oci.blob.response.frame import Frame, decode, encode

__all__ = ["Frame", "encode", "decode"]
