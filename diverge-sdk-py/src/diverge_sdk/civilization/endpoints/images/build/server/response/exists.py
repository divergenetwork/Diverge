"""The image, owned already."""

from __future__ import annotations

from diverge_sdk._model import Model

__all__ = ["Exists"]


class Exists(Model):
    """The build produced a digest the civilization already owns in its Store on
    the provider: nothing was added, and the image there is the one asked
    for. The provider's `Exists`, as it gave it."""

    digest: str
    """The manifest digest the build produced, `<algorithm>:<hex>`."""
