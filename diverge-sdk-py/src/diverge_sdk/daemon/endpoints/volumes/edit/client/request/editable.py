"""The volume as a patch sees it."""

from __future__ import annotations

from typing import Annotated

from pydantic import Field

from diverge_sdk._model import Strict
from diverge_sdk.provider.endpoints.volumes.mode import Mode

__all__ = ["Editable"]


class Editable(Strict):
    """The members of a volume an edit may change, as one JSON document: its
    size and its mode, as the provider lists them, and as the result must
    be again. The name does not change: it is the handle, and a mount
    naming it would name nothing."""

    bytes: Annotated[int, Field(ge=0, le=0xFFFF_FFFF_FFFF_FFFF)]
    """How many bytes it reserves: larger reserves more, smaller gives room
    back and is refused when the volume holds more than that."""
    mode: Mode
    """The mode it is in: see `Mode`. The content is untouched either way."""
