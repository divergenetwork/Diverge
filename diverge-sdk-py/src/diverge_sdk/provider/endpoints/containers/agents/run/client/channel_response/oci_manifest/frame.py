"""What a client's response frame carries on a manifest channel.

A manifest the caller holds, with its media type. See
`shared.containers.oci.manifest.response.Frame`.

The shared frame, under this scope's path: the path says this scope's
answer lives here, and it does, rather than naming somewhere else and
hoping a reader follows."""

from __future__ import annotations

from diverge_sdk.shared.containers.oci.manifest.response.frame import Frame, encode, decode

__all__ = ["Frame", "encode", "decode"]
