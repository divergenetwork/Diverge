"""The image, pushed."""

from __future__ import annotations

from pydantic import Field

from diverge_sdk._model import Model
from diverge_sdk.shared.containers.response.source import Source
from diverge_sdk.wire import postcard

from .... import _codec

__all__ = ["Pushed", "write_pushed", "read_pushed"]


class Pushed(Model):
    """The image pushed into the caller's Store: what a listing will
    report it by, less the time, which is now, and where it came from."""

    digest: str
    """The manifest digest of the image as the provider holds it,
    `<algorithm>:<hex>`: the request's."""
    bytes: int = Field(ge=0)
    """Its size in BYTES, as the provider counts it against the Store's
    capacity."""
    source: Source
    """Where the provider took it from: a registry it uses, or the
    caller, who proved it holds it. Never `store`: a digest the caller
    owns is `exists`. In postcard its variant's index, then the registry
    variant's reference."""


def write_pushed(writer: postcard.Writer, pushed: Pushed) -> None:
    """As postcard."""
    writer.string(pushed.digest).varint(pushed.bytes)
    _codec.write_source(writer, pushed.source)


def read_pushed(reader: postcard.Reader) -> Pushed:
    """Read from postcard."""
    digest = reader.string()
    size = reader.varint()
    return Pushed(digest=digest, bytes=size, source=_codec.read_source(reader))
