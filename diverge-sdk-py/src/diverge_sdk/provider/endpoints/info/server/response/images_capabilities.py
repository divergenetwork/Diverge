"""What a provider does with images."""

from __future__ import annotations

from pydantic import Field

from diverge_sdk._model import Model, is_empty, is_none

__all__ = ["ImagesCapabilities", "StoreCapabilities"]


class StoreCapabilities(Model):
    """A provider's Store. The object being there is the capability (listing
    the Store, pushing into it, merging and publishing what is in it, and
    deleting from it) and it has no member."""


class ImagesCapabilities(Model):
    """What the provider does with images: whether it keeps the Store, and the registries it pulls from. A provider
    that does nothing with images sends an empty object."""

    store: StoreCapabilities | None = Field(default=None, exclude_if=is_none)
    """The provider keeps the Store for its callers. With the object there the provider answers `images.list`,
    `stat`, `push` and `delete`, and `images.read` looks in it first. Absent,
    each of the four answers `unsupported`, and `read` answers `unsupported`
    when `registries` is empty as
    well."""
    registries: list[str] = Field(default_factory=list[str], exclude_if=is_empty)
    """The registries the provider pulls from, each a host. Absent,
    none."""

