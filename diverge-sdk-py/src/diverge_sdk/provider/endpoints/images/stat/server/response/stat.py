"""What a stat says about an image."""

from __future__ import annotations

from diverge_sdk._model import Model
from diverge_sdk.wire import postcard

from ....list.server.response.image import Image, read_image, write_image

__all__ = ["Stat", "write_stat", "read_stat"]


class Stat(Model):
    """What a listing says about an image, and what it was built from.

    The listing's `Image` sits inside this as a member rather than having
    its members copied in, so there is one definition of what a listing
    says. Postcard writes a nested struct as its members in place, so the
    wire reads a listing's record with one member appended. The
    Containerfile is not in the listing because it is as long as its
    author made it: a caller pays for it here, one image at a time."""

    image: Image
    """The image as a listing reports it."""
    containerfile: str | None
    """The Containerfile the image was built from, verbatim; `None` for
    an image the caller pushed or merged. One postcard byte, `0` for none
    and `1` followed by the text."""


def write_stat(writer: postcard.Writer, stat: Stat) -> None:
    """The stat as postcard."""
    write_image(writer, stat.image)
    writer.option(stat.containerfile, postcard.Writer.string)


def read_stat(reader: postcard.Reader) -> Stat:
    """The stat, read from postcard."""
    image = read_image(reader)
    return Stat(image=image, containerfile=reader.option(postcard.Reader.string))
