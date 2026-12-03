"""What a server's response frame carries on a postgres channel.

pgwire as the container wrote it, on its way to the caller's database. See `shared.containers.postgres.response.Frame`.

The shared type under this scope's own path, because this module is
real: the path says this scope's answer lives here, and it does."""

from diverge_sdk.shared.containers.postgres.response.frame import Frame, decode, encode

__all__ = ["Frame", "encode", "decode"]
