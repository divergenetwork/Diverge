"""Rename an entry of a mounted directory."""

from __future__ import annotations

from pydantic import AliasChoices, Field

from diverge_sdk._model import Strict
from diverge_sdk.shared.containers.fuse import prefixed
from diverge_sdk.shared.containers.fuse._utf8 import text
from diverge_sdk.shared.containers.fuse.error import RequestError
from diverge_sdk.shared.containers.fuse.target import put_path

__all__ = ["Rename"]


class Rename(Strict):
    """Move an entry within the mount, by its two paths. Answered with
    one `fuse.ack.Frame`.

    `[from_len: u16 BE][from: utf8...][to: utf8...]`. Neither path is
    empty: the root is never moved. A file at `to` is replaced whole (a
    program that saves by writing a temporary and renaming it over the
    real file is doing exactly this) and a directory at `to` is the
    caller's to refuse. The proxy sends no rename across mounts."""

    from_: str = Field(validation_alias=AliasChoices("from", "from_"), serialization_alias="from")
    """Where the entry is."""
    to: str
    """Where it goes."""

    def encode(self) -> bytes:
        """The source behind its length, then the destination. One way to
        fail: a source path longer than its prefix holds."""
        return put_path(self.from_) + self.to.encode("utf-8")

    @staticmethod
    def decode(data: bytes) -> Rename:
        """Decode from the bytes after the ask's tag."""
        source, to = prefixed.take(data)
        return Rename(from_=text(source, RequestError("path_utf8")), to=text(to, RequestError("path_utf8")))
