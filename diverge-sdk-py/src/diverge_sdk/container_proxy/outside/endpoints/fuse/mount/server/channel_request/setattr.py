"""Set a mounted entry's attributes."""

from __future__ import annotations

from diverge_sdk._model import Strict
from diverge_sdk.shared.containers.fuse._utf8 import text
from diverge_sdk.shared.containers.fuse.error import RequestError
from diverge_sdk.shared.containers.fuse.setattr.attrs import Attrs, decode_attrs, encode_attrs

__all__ = ["Setattr"]


class Setattr(Strict):
    """Set some of an entry's attributes, by its path. Answered with one
    `fuse.ack.Frame`.

    `[attrs: 37 bytes][path: utf8...]`: the attributes precede the path,
    so the path runs to the end and needs no prefix; see `fuse.Attrs`
    for the thirty-seven bytes. On a file mount the path is empty."""

    path: str
    """The entry's path inside the mount; empty for a file mount, and
    for a directory mount's root."""
    attrs: Attrs
    """Which attributes, and to what."""

    def encode(self) -> bytes:
        """Fixed bytes and a path's own."""
        return encode_attrs(self.attrs) + self.path.encode("utf-8")

    @staticmethod
    def decode(data: bytes) -> Setattr:
        """Decode from the bytes after the ask's tag: fewer than the
        attributes' bytes is `RequestError("truncated")`."""
        attrs, path = decode_attrs(data)
        return Setattr(path=text(path, RequestError("path_utf8")), attrs=attrs)
