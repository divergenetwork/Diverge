"""A blob pulled from the caller."""

from __future__ import annotations

from pydantic import Field

from diverge_sdk._model import Model
from diverge_sdk.wire import postcard

__all__ = ["Blob", "write_blob", "read_blob"]


class Blob(Model):
    """One blob the provider pulled from the caller and verified: the push's
    progress. Sent once per blob the provider asked the caller for,
    after its bytes arrived whole and hashed to its digest, and never
    for a blob the provider held already or took from a registry."""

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
