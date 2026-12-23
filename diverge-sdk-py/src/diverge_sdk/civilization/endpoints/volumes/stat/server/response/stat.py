"""What a walk of a volume finds."""

from __future__ import annotations

from typing import Annotated

from pydantic import Field

from diverge_sdk._model import Model

__all__ = ["Stat"]


class Stat(Model):
    """The two things a listing does not say about a volume, as the
    provider's `Stat` reports them, as of the moment of the walk: how much
    of it is used, and the hash of its content."""

    bytes_used: Annotated[int, Field(ge=0, le=0xFFFF_FFFF_FFFF_FFFF)]
    """How much of the volume is in use, in bytes, as of the walk."""
    dirhash: str
    """The hash of the volume's content, as of the walk: Go's `dirhash` of
    its root, `HashDir(root, "", Hash1)`, the `h1:` string, exactly as the
    provider defines it."""
