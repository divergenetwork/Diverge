"""What a server's response frame carries on a fuse mount channel.

`mounted` once the mount is serving; `overlaps`, `taken` or `unsupported` for a request the provider refuses on its own account, without asking the proxy; `error` for one the proxy refused, in its words: exactly one, then the finish, and a `mounted` before any ask of the id. See `shared.containers.fuse_mount.response.Frame`.

The shared type under this scope's own path, because this module is
real: the path says this scope's answer lives here, and it does."""

from diverge_sdk.shared.containers.fuse_mount.response.frame import FRAME, Frame, decode, encode

__all__ = ["Frame", "FRAME", "encode", "decode"]
