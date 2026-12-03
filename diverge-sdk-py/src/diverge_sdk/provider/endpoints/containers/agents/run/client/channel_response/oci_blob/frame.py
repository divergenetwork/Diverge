"""What a client's response frame carries on a blob channel.

One chunk of a blob the caller holds. See
`shared.containers.oci.blob.response.Frame`.

The shared frame, under this scope's path: the path says this scope's
answer lives here, and it does, rather than naming somewhere else and
hoping a reader follows."""

from __future__ import annotations

from diverge_sdk.shared.containers.oci.blob.response.frame import Frame, encode, decode

__all__ = ["Frame", "encode", "decode"]
