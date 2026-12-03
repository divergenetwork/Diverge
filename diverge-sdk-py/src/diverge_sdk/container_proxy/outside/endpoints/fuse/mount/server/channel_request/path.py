"""What an ask names when a path is all of it."""

from __future__ import annotations

from diverge_sdk._model import Strict
from diverge_sdk.shared.containers.fuse._utf8 import text
from diverge_sdk.shared.containers.fuse.error import RequestError

__all__ = ["Path"]


class Path(Strict):
    """One entry of the mount: its path relative to the mount root, empty
    for a file mount and for a directory mount's root.

    `[path: utf8...]`: the path runs to the end of the payload, so it
    needs no prefix and takes any length. This is the whole ask for
    `List`, `Remove`, `Mkdir` and `Stat`, each of which is answered by
    its own frame. The mount itself is the scope the ask rides."""

    path: str
    """The entry's path inside the mount, `/`-separated, no leading
    slash; empty is the mount itself."""

    def encode(self) -> bytes:
        """The path's bytes, which are already bytes."""
        return self.path.encode("utf-8")

    @staticmethod
    def decode(data: bytes) -> Path:
        """Decode from the bytes after the ask's tag: a path that is not
        UTF-8 is `RequestError("path_utf8")`."""
        return Path(path=text(data, RequestError("path_utf8")))
