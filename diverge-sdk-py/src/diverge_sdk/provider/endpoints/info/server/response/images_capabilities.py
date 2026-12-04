"""What a provider does with images."""

from __future__ import annotations

from pydantic import Field

from diverge_sdk._model import Model, is_empty, is_none
from diverge_sdk.shared.platform import Some

__all__ = ["ImagesCapabilities", "StoreCapabilities", "BuildCapabilities"]


class BuildCapabilities(Model):
    """The provider builds, and the platforms it builds for. The object
    being there is the capability; its list names one or more, each once:
    the platforms a build may be asked for, which need not be the
    platforms `containers` runs."""

    platforms: Some
    """The platforms the provider builds for: one or more, each once."""


class StoreCapabilities(Model):
    """What a provider's Store does beyond being kept. The Store itself
    (listing it, pushing into it, merging and publishing what is in it,
    and deleting from it) is this object being there at all."""

    build: BuildCapabilities | None = Field(default=None, exclude_if=is_none)
    """The provider builds into the Store, and for which platforms: it
    answers `images.build`. Absent, a build answers `unsupported`, the
    first and only response of its scope, and nothing is built."""


class ImagesCapabilities(Model):
    """What the provider does with images: whether it keeps the Store,
    what the Store does, and the registries it pulls from. A provider
    that does nothing with images sends an empty object."""

    store: StoreCapabilities | None = Field(default=None, exclude_if=is_none)
    """The provider keeps the Store for its callers, and what its Store
    does. With the object there the provider answers `images.list`,
    `stat`, `push` and `delete`, and `images.read` looks in it first.
    Absent, each of the four answers `unsupported`, as `images.build`
    does, and `read` answers `unsupported` when `registries` is empty as
    well."""
    registries: list[str] = Field(default_factory=list[str], exclude_if=is_empty)
    """The registries the provider pulls from, each a host. Absent,
    none."""

    def builds(self) -> bool:
        """Whether the provider builds: it keeps a Store, and its Store
        builds."""
        return self.store is not None and self.store.build is not None
