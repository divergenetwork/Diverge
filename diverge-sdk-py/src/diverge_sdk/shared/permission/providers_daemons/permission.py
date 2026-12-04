"""One grant's worth through providers."""

from __future__ import annotations

from pydantic import TypeAdapter

from diverge_sdk._model import Strict
from diverge_sdk.shared.permission.reach import Reach

from .over import Over
from .listed import Listed

__all__ = ["Permission", "PERMISSION"]


class Permission(Strict):
    """What one grant through providers allows, in the one shape
    `permission` states for actions over what exists: an object of
    `Over` actions and how far they reach, by the providers' tags. An
    object that is not this does not decode."""

    actions: list[Over]
    """The actions."""
    within: Reach[Listed]
    """How far: `"any"`, the records listed, or the tags as a test. See `Reach`."""


PERMISSION: TypeAdapter[Permission] = TypeAdapter(Permission)
