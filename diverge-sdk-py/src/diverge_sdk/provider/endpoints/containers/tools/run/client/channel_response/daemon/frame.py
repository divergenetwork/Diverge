"""What a client's response frame carries on a daemon channel.

One server frame the daemon sent on the connection, on its way to the program. See `shared.containers.daemon.server.Frame`.

The shared type under this scope's own path, because this module is
real: the path says this scope's answer lives here, and it does."""

from diverge_sdk.shared.containers.daemon.server.frame import Frame, decode, encode

__all__ = ["Frame", "encode", "decode"]
