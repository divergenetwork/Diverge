"""The image, as the registry holds it."""

from __future__ import annotations

from diverge_sdk._model import Model
from diverge_sdk.wire import postcard

__all__ = ["Published", "write_published", "read_published"]


class Published(Model):
    """The image published: the registry holds it under the repository
    named, with every tag asked for."""

    digest: str
    """The manifest digest the registry holds it by, `<algorithm>:<hex>`:
    the image's own. It is `<registry>/<name>@<digest>` there from now
    on."""


def write_published(writer: postcard.Writer, published: Published) -> None:
    """As postcard."""
    writer.string(published.digest)


def read_published(reader: postcard.Reader) -> Published:
    """Read from postcard."""
    return Published(digest=reader.string())
