"""The image a merge made."""

from __future__ import annotations

from pydantic import Field

from diverge_sdk._model import Model
from diverge_sdk.wire import postcard

__all__ = ["Merged", "write_merged", "read_merged"]


class Merged(Model):
    """The image a merge made, now in the caller's Store."""

    digest: str
    """The manifest digest of the new image, `<algorithm>:<hex>`: the
    digest of the index the provider wrote."""
    bytes: int = Field(ge=0)
    """Its size in BYTES: every blob it reaches and its manifests, as the
    provider counts them."""


def write_merged(writer: postcard.Writer, merged: Merged) -> None:
    """As postcard."""
    writer.string(merged.digest).varint(merged.bytes)


def read_merged(reader: postcard.Reader) -> Merged:
    """Read from postcard."""
    digest = reader.string()
    return Merged(digest=digest, bytes=reader.varint())
