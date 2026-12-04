"""One grant's worth over images."""

from __future__ import annotations

from pydantic import TypeAdapter

from diverge_sdk._model import Strict
from diverge_sdk.shared.permission.reach import Reach

from .action import Action
from .listed import Listed

__all__ = ["Permission", "PERMISSION"]


class Permission(Strict):
    """What one grant over images allows, in the one shape `permission`
    states for actions over what exists: an object of `Action`s and how
    far they reach, by the tags of the providers whose Stores they act
    on. An object that is not this does not decode, and neither does a
    bare array of actions."""

    actions: list[Action]
    """The actions."""
    within: Reach[Listed]
    """How far: `"any"`, the records listed, or the tags as a test. See `Reach`."""


PERMISSION: TypeAdapter[Permission] = TypeAdapter(Permission)
