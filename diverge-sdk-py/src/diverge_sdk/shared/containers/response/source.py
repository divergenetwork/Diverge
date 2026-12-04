"""Where a provider took an image from."""

from __future__ import annotations

from typing import Literal

from pydantic import TypeAdapter

from diverge_sdk._model import Model, Strict

__all__ = ["Source", "SOURCE", "Registry", "RegistrySource"]


class RegistrySource(Model):
    """What a registry variant says: the reference the image was taken by."""

    reference: str
    """`<registry>/<name>@<digest>`."""


class Registry(Strict):
    """A registry the provider uses served the image."""

    registry: RegistrySource


Source = Registry | Literal["client"] | Literal["store"]
"""Where a provider took an image from: a registry it uses, the
caller, who proved it holds it (`"client"`), or the caller's own Store
(`"store"`, a run's answer only). On the wire
`{"registry":{"reference":"..."}}`, `"client"` or `"store"`. A push
never answers `store`: a digest owned already is `exists`."""

SOURCE: TypeAdapter[Registry | Literal["client", "store"]] = TypeAdapter(Source)
