"""One grant's worth over the daemons connected through providers."""

from __future__ import annotations



from pydantic import TypeAdapter

from diverge_sdk._model import Strict
from diverge_sdk.shared.permission.within import Within
from diverge_sdk.shared.permission.providers_daemons.over import Over
from diverge_sdk.daemon.grant.providers.reach import Reach

__all__ = ["Permission", "PERMISSION", "OverVariant"]


class OverVariant(Strict):
    """Over what exists: the `Over` actions held, reaching every one, or
    only those the `Reach` lets through, read as a test."""

    actions: list[Over]
    """The actions."""
    within: Within[Reach]
    """How far: `"any"`, or the reach as a test."""


Permission = OverVariant
"""What one grant over the daemons connected through providers allows, in the one shape `grant` states
for actions over what exists: an object of `Over` actions and how far they
reach. An object that is not this does not validate."""

PERMISSION: TypeAdapter[OverVariant] = TypeAdapter(Permission)
