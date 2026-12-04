"""What a client's response frame carries on a prove channel.

The 32 bytes of the proof that the caller holds the image. See
`shared.containers.oci.prove.response.Frame`.

The shared frame, under this scope's path: the path says this scope's
answer lives here, and it does, rather than naming somewhere else and
hoping a reader follows."""

from __future__ import annotations

from diverge_sdk.shared.containers.oci.prove.response.frame import Frame, encode, decode

__all__ = ["Frame", "encode", "decode"]
