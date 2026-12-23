"""The image, built."""

from __future__ import annotations

from typing import Annotated

from pydantic import Field

from diverge_sdk._model import Model

__all__ = ["Built"]


class Built(Model):
    """The image built into the civilization's Store on the provider: the
    provider's `Built`, as it gave it."""

    digest: str
    """The manifest digest of the image as the provider holds it,
    `<algorithm>:<hex>`: what a template's image names."""
    bytes: Annotated[int, Field(ge=0, le=0xFFFF_FFFF_FFFF_FFFF)]
    """Its size in BYTES, as the provider counts it against the Store's
    capacity."""
