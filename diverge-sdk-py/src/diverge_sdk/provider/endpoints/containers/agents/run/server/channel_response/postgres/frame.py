"""What a server's response frame carries on a postgres channel.

The bytes the container wrote, verbatim. See
`shared.containers.postgres.response.Frame`.

The shared frame, under this scope's path: the path says this scope's
answer lives here, and it does, rather than naming somewhere else and
hoping a reader follows."""

from __future__ import annotations

from diverge_sdk.shared.containers.postgres.response.frame import Frame, encode, decode

__all__ = ["Frame", "encode", "decode"]
