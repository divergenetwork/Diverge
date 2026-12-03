"""What a client's response frame carries on an oci manifest channel.

A manifest the caller holds, with its media type. See `shared.containers.oci.manifest.response.Frame`.

The shared type under this scope's own path, because this module is
real: the path says this scope's answer lives here, and it does."""

from diverge_sdk.shared.containers.oci.manifest.response.frame import Frame, decode, encode

__all__ = ["Frame", "encode", "decode"]
