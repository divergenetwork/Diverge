"""The ask that names a mount and a path, and nothing more."""

from __future__ import annotations

from diverge_sdk._model import Model

from . import prefixed
from ._utf8 import text
from .error import RequestEncodeError, RequestError

__all__ = ["Target", "encode_target", "decode_target", "put_id", "put_path"]


class Target(Model):
    """One entry of one mount: the mount's id, and the entry's path
    relative to the mount root (empty for a file mount, and for a
    directory mount's root): `[id_len: u16 BE][id: utf8...][path: utf8...]`.

    The path runs to the end of the payload, so it needs no prefix and
    takes any length. This is the whole ask for `stat`, `list`,
    `remove` and `mkdir`, each of which is answered by its own frame."""

    id: str
    """The mount's id, as the caller minted it."""
    path: str
    """The entry's path relative to the mount root: `/`-separated UTF-8,
    no leading slash, empty for a file mount and for the directory root."""


def put_id(id_: str) -> bytes:
    """An id behind its length; one too long is `RequestEncodeError`."""
    data = id_.encode("utf-8")
    out = prefixed.put(data)
    if out is None:
        raise RequestEncodeError("id_length", len(data))
    return out


def put_path(path: str) -> bytes:
    """A path behind its length; one too long is `RequestEncodeError`."""
    data = path.encode("utf-8")
    out = prefixed.put(data)
    if out is None:
        raise RequestEncodeError("path_length", len(data))
    return out


def encode_target(target: Target) -> bytes:
    """The id behind its length, then the path."""
    return put_id(target.id) + target.path.encode("utf-8")


def decode_target(data: bytes) -> Target:
    """A target out of its bytes."""
    id_, path = prefixed.take(data)
    return Target(id=text(id_, RequestError("id_utf8")), path=text(path, RequestError("path_utf8")))
