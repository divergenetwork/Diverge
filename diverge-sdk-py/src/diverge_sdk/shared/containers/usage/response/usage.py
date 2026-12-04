"""A count of bytes in use."""

from __future__ import annotations

from typing import Annotated

from pydantic import Field

from diverge_sdk._model import Model

__all__ = ["Usage"]


class Usage(Model):
    """How much a container is using, in bytes, as the provider measured
    it when it answered. One JSON object of one member:
    `{"bytes":435595145}`."""

    bytes: Annotated[int, Field(ge=0, le=0xFFFF_FFFF_FFFF_FFFF)]
    """The count, in bytes."""
