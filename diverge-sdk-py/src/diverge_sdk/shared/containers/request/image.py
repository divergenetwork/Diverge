"""The image a container runs."""

from __future__ import annotations

from pydantic import Field

from diverge_sdk._model import Model, is_empty

from .reference import Reference

__all__ = ["Image", "hashed"]


class Image(Model):
    """The image, by its manifest digest and the references under which
    its bytes may be fetched. A digest cannot be repointed at different
    content, so an image means the same bytes every time, wherever they
    come from: that is the whole of what the wire asserts. The
    references are not the image (the same bytes sit under different
    names on different registries) and an id that hashes an image
    hashes it with none; see `hashed`."""

    digest: str
    """The manifest digest, `<algorithm>:<hex>`."""
    references: list[Reference] = Field(default_factory=list[Reference], exclude_if=is_empty)
    """Where the bytes may be fetched, each a registry and a path there.
    Absent when there are none."""

    def hashed(self) -> Image:
        """The image as an id hashes it: the digest with no references."""
        return hashed(self)


def hashed(image: Image) -> Image:
    """The image as an id hashes it: the digest with no references."""
    return Image(digest=image.digest)
