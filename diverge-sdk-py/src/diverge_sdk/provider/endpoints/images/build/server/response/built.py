"""The image, built."""

from __future__ import annotations

from pydantic import Field

from diverge_sdk._model import Model
from diverge_sdk.wire import postcard

__all__ = ["Built", "write_built", "read_built"]


class Built(Model):
    """The image built into the caller's Store: what a listing will
    report it by, less the time, which is now."""

    digest: str
    """The manifest digest of the image as the provider holds it,
    `<algorithm>:<hex>`: what a container request names."""
    bytes: int = Field(ge=0)
    """Its size in BYTES, as the provider counts it against the Store's
    capacity."""


def write_built(writer: postcard.Writer, built: Built) -> None:
    """As postcard."""
    writer.string(built.digest).varint(built.bytes)


def read_built(reader: postcard.Reader) -> Built:
    """Read from postcard."""
    digest = reader.string()
    return Built(digest=digest, bytes=reader.varint())
