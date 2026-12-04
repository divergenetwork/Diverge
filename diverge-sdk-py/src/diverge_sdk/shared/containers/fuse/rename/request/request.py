"""The ask: the mount, and the two paths."""

from __future__ import annotations

from pydantic import AliasChoices, Field

from diverge_sdk._model import Model

from ... import prefixed
from ..._utf8 import text
from ...error import RequestError
from ...target import put_id, put_path

__all__ = ["Request", "encode", "decode"]


class Request(Model):
    """Move an entry within one mount, by the mount's id and the two
    paths: `[id_len: u16 BE][id...][from_len: u16 BE][from...][to...]`.
    Answered with one ack `Frame`.

    Neither path is empty: the root is never moved. A file at `to` is
    replaced whole (a program that saves by writing a temporary and
    renaming it over the real file is doing exactly this) and a
    directory at `to` is the caller's to refuse. The proxy sends no
    rename across mounts."""

    id: str
    """The mount's id."""
    from_: str = Field(validation_alias=AliasChoices("from", "from_"), serialization_alias="from")
    """Where the entry is. `from` as the Rust names it."""
    to: str
    """Where it goes."""


def encode(request: Request) -> bytes:
    """The id and the source behind their lengths, then the destination."""
    return put_id(request.id) + put_path(request.from_) + request.to.encode("utf-8")


def decode(data: bytes) -> Request:
    """A request out of its bytes."""
    id_, rest = prefixed.take(data)
    from_, to = prefixed.take(rest)
    return Request(
        id=text(id_, RequestError("id_utf8")),
        from_=text(from_, RequestError("path_utf8")),
        to=text(to, RequestError("path_utf8")),
    )
