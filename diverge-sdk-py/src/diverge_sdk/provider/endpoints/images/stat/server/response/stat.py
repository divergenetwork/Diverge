"""What a stat says about an image."""

from __future__ import annotations

from diverge_sdk._model import Model
from diverge_sdk.wire import postcard

from ....list.server.response.image import Image, read_image, write_image

__all__ = ["Stat", "write_stat", "read_stat"]


class Stat(Model):
    """What a listing says about one image.

    The listing's `Image` sits inside this as a member rather than having
    its members copied in, so there is one definition of what a listing
    says. Postcard writes a nested struct as its members in place, so the
    wire reads as a listing's record does."""

    image: Image
    """The image as a listing reports it."""


def write_stat(writer: postcard.Writer, stat: Stat) -> None:
    """The stat as postcard."""
    write_image(writer, stat.image)


def read_stat(reader: postcard.Reader) -> Stat:
    """The stat, read from postcard."""
    return Stat(image=read_image(reader))
