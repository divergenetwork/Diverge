"""A blob uploaded to the registry."""

from __future__ import annotations

from pydantic import Field

from diverge_sdk._model import Model
from diverge_sdk.wire import postcard

__all__ = ["Blob", "write_blob", "read_blob"]


class Blob(Model):
    """One blob the provider uploaded to the registry: the publish's
    progress. Sent once per blob the registry took from the provider,
    after the registry accepted it whole, and never for a blob the
    registry held already."""

    digest: str
    """The blob's digest, `<algorithm>:<hex>`."""
    bytes: int = Field(ge=0)
    """Its size in BYTES."""


def write_blob(writer: postcard.Writer, blob: Blob) -> None:
    """As postcard."""
    writer.string(blob.digest).varint(blob.bytes)


def read_blob(reader: postcard.Reader) -> Blob:
    """Read from postcard."""
    digest = reader.string()
    return Blob(digest=digest, bytes=reader.varint())
