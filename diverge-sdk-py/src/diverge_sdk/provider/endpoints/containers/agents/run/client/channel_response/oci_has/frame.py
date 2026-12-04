"""What a client's response frame carries on a has channel.

Whether the caller holds the image, and under what name. See
`shared.containers.oci.has.response.Frame`.

The shared frame, under this scope's path: the path says this scope's
answer lives here, and it does, rather than naming somewhere else and
hoping a reader follows."""

from __future__ import annotations

from diverge_sdk.shared.containers.oci.has.response.frame import Frame, encode, decode

__all__ = ["Frame", "encode", "decode"]
