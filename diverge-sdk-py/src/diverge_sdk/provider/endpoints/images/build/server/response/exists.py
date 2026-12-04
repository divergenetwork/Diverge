"""The image, owned already."""

from __future__ import annotations

from diverge_sdk._model import Model
from diverge_sdk.wire import postcard

__all__ = ["Exists", "write_exists", "read_exists"]


class Exists(Model):
    """The build produced a digest the caller already owns in its Store:
    nothing was added, and the image the caller has is the one it asked
    for."""

    digest: str
    """The manifest digest the build produced, `<algorithm>:<hex>`."""


def write_exists(writer: postcard.Writer, exists: Exists) -> None:
    """As postcard."""
    writer.string(exists.digest)


def read_exists(reader: postcard.Reader) -> Exists:
    """Read from postcard."""
    return Exists(digest=reader.string())
