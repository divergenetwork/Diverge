"""What a client's response frame carries on a fuse stat channel.

What the entry is and how long, that there is nothing there, or an error. See `shared.containers.fuse.stat.response.Frame`.

The shared type under this scope's own path, because this module is
real: the path says this scope's answer lives here, and it does."""

from diverge_sdk.shared.containers.fuse.stat.response.frame import FRAME, Frame, decode, encode

__all__ = ["Frame", "FRAME", "encode", "decode"]
