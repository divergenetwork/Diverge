"""What a server's response frame carries on a daemon channel.

One client frame the program sent on the connection, on its way to the daemon. See `shared.containers.daemon.client.Frame`.

The shared type under this scope's own path, because this module is
real: the path says this scope's answer lives here, and it does."""

from diverge_sdk.shared.containers.daemon.client.frame import Frame, decode, encode

__all__ = ["Frame", "encode", "decode"]
