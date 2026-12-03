"""One place an image's bytes may be fetched from."""

from __future__ import annotations

from diverge_sdk._model import Model

__all__ = ["Reference"]


class Reference(Model):
    """One place the bytes an image's digest names may be fetched from:
    a registry, and the repository path there. A reference locates and
    does not identify (the digest does), so an image may carry none,
    one or several."""

    registry: str
    """The registry's host, as a reference names it before its first
    `/`: `docker.io`, `ghcr.io`, `registry.example.com:5000`. No scheme
    and no path."""
    name: str
    """The repository path at that registry: `library/nginx`,
    `myorg/myimage`. No host and no tag."""
