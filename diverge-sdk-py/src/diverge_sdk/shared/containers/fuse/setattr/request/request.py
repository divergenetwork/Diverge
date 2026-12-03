"""The ask: the mount, the attributes to set, and the entry's path in it."""

from __future__ import annotations

from diverge_sdk._model import Model

from ... import prefixed
from ..._utf8 import text
from ...error import RequestError
from ...target import put_id
from ..attrs import Attrs, decode_attrs, encode_attrs

__all__ = ["Request", "encode", "decode"]


class Request(Model):
    """Set some of an entry's attributes, by the mount's id and the
    entry's path in it: `[id_len: u16 BE][id...][attrs: 29 bytes]
    [path...]`, the path running to the end. Answered with one ack
    `Frame`. What a `chmod(2)`, a `chown(2)` and a `utimensat(2)` become;
    a size is a `truncate` of its own."""

    id: str
    """The mount's id."""
    path: str
    """The entry's path inside the mount; empty is the mount itself."""
    attrs: Attrs
    """What to set."""


def encode(request: Request) -> bytes:
    """The id behind its length, the attributes, then the path."""
    return put_id(request.id) + encode_attrs(request.attrs) + request.path.encode("utf-8")


def decode(data: bytes) -> Request:
    """A request out of its bytes."""
    id_, rest = prefixed.take(data)
    attrs, path = decode_attrs(rest)
    return Request(id=text(id_, RequestError("id_utf8")), path=text(path, RequestError("path_utf8")), attrs=attrs)
