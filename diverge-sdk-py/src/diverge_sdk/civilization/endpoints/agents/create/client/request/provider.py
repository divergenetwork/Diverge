"""The one provider a template pins its containers to, and the volumes
they mount there."""

from __future__ import annotations

from pydantic import Field

from diverge_sdk._model import Model, is_empty
from diverge_sdk.shared.identity import Identity

from .volume_mount import VolumeMount

__all__ = ["Provider"]


class Provider(Model):
    """Pin every agent, or every tool, made from a template to one
    provider, and mount that provider's volumes in each. Named on a
    `civilization.template.Template`, and fixed with it.

    A volume is a provider's own, meaning nothing to any other, so a
    container that mounts volumes can run on one provider only, the one
    the volumes belong to, and this is where a template says so: the
    provider by its `Identity`, as the civilization knows it (the same object
    an agent's log names a provider by, its `(issuer, subject)`; one the
    civilization does not accept is the template create's error), and the
    mounts by that provider's names. A template without one leaves the
    provider to the create: see `civilization.create.Inner`."""

    identity: Identity
    """Which provider. See `Identity`."""
    volume_mounts: list[VolumeMount] = Field(default_factory=list[VolumeMount], exclude_if=is_empty)
    """Volumes of that provider, made visible inside the container.
    Ordered, and applied in order; the `volume_name` is a name in the
    civilization's listing from THAT provider. No mount's path, in any list of
    the template or of a create from it, is a prefix of another's. Empty
    is the template create's error: a template names a provider only for
    the volumes of it that it mounts. Every volume named is one the
    provider lists when the template is made, and the template holds it
    until the template is deleted."""
