"""The image, owned already."""

from __future__ import annotations

from diverge_sdk._model import Model
from diverge_sdk.wire import postcard

__all__ = ["Exists", "write_exists", "read_exists"]


class Exists(Model):
    """The caller already owns the digest in its Store, and holds every
    platform named: nothing was pushed, nothing moved, and the image the
    caller has is the one it named."""

    digest: str
    """The manifest digest, as the request named it, `<algorithm>:<hex>`."""


def write_exists(writer: postcard.Writer, exists: Exists) -> None:
    """As postcard."""
    writer.string(exists.digest)


def read_exists(reader: postcard.Reader) -> Exists:
    """Read from postcard."""
    return Exists(digest=reader.string())
