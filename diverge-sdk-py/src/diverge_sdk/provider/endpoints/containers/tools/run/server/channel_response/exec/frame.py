"""What a server's response frame carries on an exec channel.

An exec channel's responses: the command's stream, as `shared.containers.exec` states it, relayed from the proxy as it is.

The shared type under this scope's own path, because this module is
real: the path says this scope's answer lives here, and it does."""

from diverge_sdk.shared.containers.exec.response.frame import FRAME, Frame, Owned, decode, encode

__all__ = ["Frame", "FRAME", "Owned", "encode", "decode"]
