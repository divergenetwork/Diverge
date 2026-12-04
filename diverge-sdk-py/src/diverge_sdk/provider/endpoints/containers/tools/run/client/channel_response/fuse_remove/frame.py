"""What a client's response frame carries on a fuse remove channel.

Ok, or an error. See `shared.containers.fuse.remove.response.Frame`.

The shared type under this scope's own path, because this module is
real: the path says this scope's answer lives here, and it does."""

from diverge_sdk.shared.containers.fuse.remove.response import FRAME, Frame, decode, encode

__all__ = ["Frame", "FRAME", "encode", "decode"]
